# WireGuard setup

This folder contains a simple script to generate WireGuard server and client configurations for quick VPN setup.

Usage:

```bash
# generate default client config and QR
sudo ./wireguard/generate_server_and_client.sh default-client

# output will be placed under wireguard/output/
```

Notes:
- The script generates keys and writes `server.conf` and `<client>.conf` into `wireguard/output/`.
- You must set `<SERVER_PUBLIC_IP_OR_HOST>` in the generated client config before importing on the mobile device.
- The bootstrap script can call this generator with `--wg-setup` to create initial configs.
