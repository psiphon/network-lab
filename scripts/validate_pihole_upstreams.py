#!/usr/bin/env python3
"""Validate PIHOLE_UPSTREAMS environment variable.

Exits with code 0 on success. Exits 1 if any upstream is invalid or if no public fallback found.

Usage:
  PIHOLE_UPSTREAMS=8.8.8.8,1.1.1.1 python scripts/validate_pihole_upstreams.py
"""
import os
import sys
import ipaddress
import socket


def is_ip(s: str) -> bool:
    try:
        ipaddress.ip_address(s)
        return True
    except Exception:
        return False


def resolves(s: str) -> bool:
    try:
        socket.gethostbyname(s)
        return True
    except Exception:
        return False


def main():
    raw = os.getenv('PIHOLE_UPSTREAMS')
    if not raw:
        print('PIHOLE_UPSTREAMS is not set', file=sys.stderr)
        sys.exit(1)

    items = [i.strip() for i in raw.split(',') if i.strip()]
    if not items:
        print('No upstreams specified', file=sys.stderr)
        sys.exit(1)

    invalid = []
    for u in items:
        if is_ip(u):
            continue
        if resolves(u):
            continue
        invalid.append(u)

    if invalid:
        print('Invalid/unresolvable upstreams:', ','.join(invalid), file=sys.stderr)
        sys.exit(1)

    # ensure at least one well-known public fallback is present
    public_fallbacks = {'8.8.8.8', '8.8.4.4', '1.1.1.1', '9.9.9.9'}
    if not any(u in public_fallbacks for u in items):
        print('Warning: no well-known public fallback (Google/Cloudflare/Quad9) found in upstreams', file=sys.stderr)
        # treat as failure to force operator attention
        sys.exit(1)

    print('Pi-hole upstreams validated:', ','.join(items))


if __name__ == '__main__':
    main()
