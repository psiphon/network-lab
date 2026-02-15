#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DRY_RUN=0
YES=0

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift;;
    --yes) YES=1; shift;;
    *) shift;;
  esac
done

echo "Bootstrapping home-lab on host: $ROOT"

if [ "$DRY_RUN" -eq 1 ]; then
  echo "Dry run: no changes will be made";
fi

if [ "$EUID" -ne 0 ]; then
  echo "This script must be run as root" >&2
  exit 1
fi

if [ -f /etc/os-release ]; then
  #!/usr/bin/env bash
  set -euo pipefail

  ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  DRY_RUN=0
  YES=0
  WG_SETUP=0

  while [[ "$#" -gt 0 ]]; do
    case "$1" in
      --dry-run) DRY_RUN=1; shift;;
      --yes) YES=1; shift;;
      --wg-setup) WG_SETUP=1; shift;;
      *) shift;;
    esac
  done

  echo "Bootstrapping home-lab on host: $ROOT"

  if [ "$DRY_RUN" -eq 1 ]; then
    echo "Dry run: no changes will be made";
  fi

  if [ "$EUID" -ne 0 ]; then
    echo "This script must be run as root" >&2
    exit 1
  fi

  if [ -f /etc/os-release ]; then
    . /etc/os-release
    DISTRO=$ID
  else
    echo "Cannot detect distro" >&2; exit 1
  fi

  echo "Detected distro: $DISTRO"

  install_packages_apt() {
    apt update
    apt install -y curl ca-certificates gnupg lsb-release apt-transport-https git jq wireguard qrencode
  }

  install_packages_dnf() {
    dnf install -y curl ca-certificates gnupg git jq wireguard-tools qrencode
  }

  if [ "$DRY_RUN" -eq 0 ]; then
    if [[ "$DISTRO" == "ubuntu" || "$DISTRO" == "debian" ]]; then
      install_packages_apt
    elif [[ "$DISTRO" == "fedora" ]]; then
      install_packages_dnf
    else
      echo "Unsupported distro: $DISTRO - please install Docker and WireGuard manually";
    fi
  fi

  mkdir -p "$ROOT/infrastructure/logs"
  chown root:adm "$ROOT/infrastructure/logs" || true
  chmod 750 "$ROOT/infrastructure/logs" || true

  if [ -f "$ROOT/infrastructure/logrotate/home_lab" ]; then
    cp "$ROOT/infrastructure/logrotate/home_lab" /etc/logrotate.d/home_lab
    echo "Installed logrotate policy"
  fi

  # Install optional log backup script and systemd timer when present
  if [ -f "$ROOT/scripts/backup-logs.sh" ]; then
    install -m 0755 "$ROOT/scripts/backup-logs.sh" /usr/local/bin/backup-home-lab-logs.sh || true
    if [ -d "$ROOT/scripts/systemd" ]; then
      cp "$ROOT/scripts/systemd/home-lab-backup.service" /etc/systemd/system/home-lab-backup.service 2>/dev/null || true
      cp "$ROOT/scripts/systemd/home-lab-backup.timer" /etc/systemd/system/home-lab-backup.timer 2>/dev/null || true
      systemctl daemon-reload || true
      systemctl enable --now home-lab-backup.timer || true
      echo "Installed home-lab log backup timer"
    fi
  fi

  # If SELinux tools present, ensure /var/log/home_lab has container-friendly label
  if command -v semanage >/dev/null 2>&1 && command -v restorecon >/dev/null 2>&1; then
    if [ -d "/var/log/home_lab" ]; then
      semanage fcontext -a -t container_file_t "/var/log/home_lab(/.*)?" || true
      restorecon -Rv /var/log/home_lab || true
      echo "Applied SELinux labels to /var/log/home_lab"
    fi
  fi

  if [ "$DRY_RUN" -eq 0 ]; then
    # Install docker (simple safe path) if missing
    if ! command -v docker >/dev/null 2>&1; then
      curl -fsSL https://get.docker.com | sh
      systemctl enable --now docker
    fi

    # Install docker compose plugin if needed (compose v2)
    if ! docker compose version >/dev/null 2>&1; then
      if [[ "$DISTRO" == "ubuntu" || "$DISTRO" == "debian" ]]; then
        apt-get update || true
        apt-get install -y docker-compose-plugin || true
      elif [[ "$DISTRO" == "fedora" ]]; then
        dnf -y install docker-compose-plugin || true
      fi
    fi

    # NVIDIA GPU detection and driver/toolkit install (Ubuntu/Debian path)
    if (command -v lspci >/dev/null 2>&1 && lspci | grep -i nvidia >/dev/null 2>&1) || command -v nvidia-smi >/dev/null 2>&1; then
      echo "NVIDIA GPU detected. Ensuring drivers and nvidia-container-toolkit are installed."
      if ! command -v nvidia-smi >/dev/null 2>&1; then
        if [[ "$DISTRO" == "ubuntu" || "$DISTRO" == "debian" ]]; then
          apt-get update
          apt-get install -y ubuntu-drivers-common || true
          ubuntu-drivers autoinstall || true
        else
          echo "NVIDIA driver installation for $DISTRO not automated by this script. Please install drivers manually."
        fi
      fi

      # Install nvidia-container-toolkit (Debian/Ubuntu)
      if [[ "$DISTRO" == "ubuntu" || "$DISTRO" == "debian" ]]; then
        distribution="$(. /etc/os-release && echo $ID$VERSION_ID)"
        curl -s -L https://nvidia.github.io/nvidia-container-runtime/gpgkey | apt-key add - || true
        curl -s -L https://nvidia.github.io/nvidia-container-runtime/${distribution}/nvidia-container-runtime.list | tee /etc/apt/sources.list.d/nvidia-container-runtime.list >/dev/null || true
        apt-get update || true
        apt-get install -y nvidia-container-toolkit || true
        systemctl restart docker || true
      else
        echo "Please install nvidia-container-toolkit for $DISTRO manually."
      fi
    else
      echo "No NVIDIA GPU detected. Skipping NVIDIA driver/toolkit installation."
    fi

    # Create systemd unit to bring up stack at boot
    cat >/etc/systemd/system/home-lab.service <<EOF
  [Unit]
  Description=Home Lab stack
  After=docker.service

  [Service]
  Type=oneshot
  RemainAfterExit=yes
  WorkingDirectory=$ROOT
  ExecStart=/usr/bin/docker compose up -d
  ExecStop=/usr/bin/docker compose down

  [Install]
  WantedBy=multi-user.target
  EOF
    systemctl daemon-reload
    systemctl enable --now home-lab.service || true

    # Optionally setup WireGuard server and a default client
    if [ "$WG_SETUP" -eq 1 ]; then
      echo "Running WireGuard setup..."
      # Run the wireguard setup script to generate configs in $ROOT/wireguard/output
      if [ -x "$ROOT/wireguard/generate_server_and_client.sh" ]; then
        "$ROOT/wireguard/generate_server_and_client.sh" default-client || true
        echo "WireGuard configs generated under $ROOT/wireguard/output"
      else
        echo "WireGuard generation script not found or not executable: $ROOT/wireguard/generate_server_and_client.sh"
      fi
    fi
  fi

  echo "Bootstrap completed (dry-run=$DRY_RUN)"
