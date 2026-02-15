#!/usr/bin/env python3
"""Validate ml-llm /generate endpoint by sending a minimal request and printing result.

Usage:
  python scripts/validate_ml_endpoint.py --url http://127.0.0.1:8001/generate
"""
import argparse
import sys
import json

try:
    import requests
except Exception:
    print('Please install requests: python -m pip install requests', file=sys.stderr)
    raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--url', default='http://127.0.0.1:8001/generate')
    args = p.parse_args()

    payload = {
        'prompt': 'Hello. This is a runtime validation. Reply briefly.',
        'max_new_tokens': 16
    }

    try:
        r = requests.post(args.url, json=payload, timeout=20)
    except Exception as e:
        print('Request failed:', e, file=sys.stderr)
        sys.exit(1)

    print('Status:', r.status_code)
    try:
        print(json.dumps(r.json(), indent=2))
    except Exception:
        print(r.text)

    if r.status_code != 200:
        sys.exit(1)


if __name__ == '__main__':
    main()
