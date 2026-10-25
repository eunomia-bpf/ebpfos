#!/usr/bin/env python3
"""Publish an explicit verified WK selection through the shared Git workflow."""
import argparse
import fcntl
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))


def verify_selection(root, selection):
    for path, expected in selection['expected'].items():
        source = root / path
        edits = selection.get('row_edits', {}).get(path)
        if edits:
            if isinstance(edits[0], str):
                edits = [edits]
            lines = source.read_text().splitlines()
            for prefix, wanted in edits:
                if [line for line in lines if line.startswith(prefix)] != [wanted]:
                    raise ValueError('Verified owned row changed: ' + path + ' ' + prefix)
            continue
        actual = hashlib.sha256(source.read_bytes()).hexdigest() if source.exists() else None
        if actual != expected:
            raise ValueError('Verified selection changed: ' + path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path)
    parser.add_argument('--receipt', type=Path)
    parser.add_argument('--watch', action='store_true', help='flush the shared publication queue')
    args = parser.parse_args()
    if args.watch:
        from publication import main as watch
        sys.argv = ['publication.py', '--watch']
        return watch()
    if not args.selection or not args.receipt:
        parser.error('--selection and --receipt are required for one verified step')
    selection = json.loads(gzip.decompress(args.selection.read_bytes()))
    from publication import INTERVAL, last_publication, index_ready
    from owned_rows import _publish_reserved
    priority = (ROOT / '.build/wk-whole-kernel/publication-owned.lock').open('a')
    fcntl.flock(priority, fcntl.LOCK_EX)
    while True:
        try:
            index_ready(ROOT)
            delay = last_publication(ROOT) + INTERVAL - time.time()
            if delay > 0:
                time.sleep(min(20, delay))
                continue
            verify_selection(ROOT, selection)
            commit = _publish_reserved(ROOT, selection['paths'], selection['row_edits'], selection['note'],
                patch_edits={path: value.encode() for path, value in selection.get('patch_edits', {}).items()},
                coalesce_pending=True, pending_whole_files=('experiments/wk-whole-kernel/STATUS.md',))
            args.receipt.write_bytes(gzip.compress(json.dumps(dict(commit=commit, pushed=True)).encode()))
            print(json.dumps(dict(commit=commit, pushed=True)), flush=True)
            return
        except RuntimeError:
            # The existing helper removes stale locks. Fresh Git activity is
            # retried without staging a different or newly generated report.
            if not (ROOT / '.git/index.lock').exists():
                raise
            time.sleep(10)


if __name__ == '__main__':
    main()
