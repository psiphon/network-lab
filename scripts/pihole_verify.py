#!/usr/bin/env python3
"""Verify Pi-hole admin token and connectivity.

Usage: set PIHOLE_API_TOKEN and PIHOLE_BASE_URL (optional) environment variables and run.
"""
import os
import sys
import httpx


def main():
    token = os.getenv('PIHOLE_API_TOKEN')
    base = os.getenv('PIHOLE_BASE_URL', 'http://127.0.0.1')
    if not token:
        print('PIHOLE_API_TOKEN not set in environment', file=sys.stderr)
        return 2
    url = f"{base.rstrip('/')}/admin/api.php"
    params = {'action': 'status'}
    params['token'] = token
    try:
        r = httpx.get(url, params=params, timeout=10.0)
        if r.status_code == 200:
            print('Pi-hole API reachable and token accepted')
            return 0
        else:
            print('Pi-hole API returned', r.status_code, r.text)
            return 3
    except Exception as e:
        print('Error calling Pi-hole API:', e, file=sys.stderr)
        return 4


if __name__ == '__main__':
    raise SystemExit(main())
