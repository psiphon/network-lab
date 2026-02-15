#!/usr/bin/env python3
"""Download a model from Hugging Face into the local `models/` folder.

Usage:
  HF_TOKEN=... python scripts/download_model.py --repo-id <repo-id> --dest models

This uses `huggingface_hub.snapshot_download` and requires `huggingface-hub` to be installed.
"""
import argparse
import os
import sys

try:
    from huggingface_hub import snapshot_download
except Exception as e:
    print("Please install huggingface-hub: python -m pip install huggingface-hub", file=sys.stderr)
    raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo-id", required=True, help="Hugging Face repo id (e.g. facebook/opt-125m)")
    p.add_argument("--dest", default="models", help="Destination base directory")
    p.add_argument("--revision", default=None, help="Revision or tag to download")
    p.add_argument("--local-dir", default=None, help="Optional local subdir name (defaults to repo-id with / replaced)")
    args = p.parse_args()

    token = os.getenv('HF_TOKEN') or os.getenv('HUGGINGFACE_TOKEN')
    dest_base = args.dest
    local_dir = args.local_dir or args.repo_id.replace('/', '_')
    dest_path = os.path.join(dest_base, local_dir)
    os.makedirs(dest_path, exist_ok=True)

    print(f"Downloading {args.repo_id} to {dest_path} ...")
    kwargs = {k: v for k, v in {
        'repo_id': args.repo_id,
        'revision': args.revision,
        'cache_dir': None,
        'local_dir': dest_path,
        'use_auth_token': token,
    }.items() if v is not None}

    try:
        snapshot_download(**kwargs)
        print("Download complete")
    except Exception as e:
        print("Download failed:", e, file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
