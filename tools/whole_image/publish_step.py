#!/usr/bin/env python3
"""Publish an explicit verified WK selection through the shared Git workflow."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    selection = json.loads(gzip.decompress(args.selection.read_bytes()))
    from publication import INTERVAL, last_publication, index_ready
    from owned_rows import publish
    while True:
        try:
            index_ready(ROOT)
            delay = last_publication(ROOT) + INTERVAL - time.time()
            if delay > 0:
                time.sleep(min(20, delay))
                continue
            for path, expected in selection['expected'].items():
                source = ROOT / path
                actual = hashlib.sha256(source.read_bytes()).hexdigest() if source.exists() else None
                if actual != expected:
                    raise ValueError('Verified selection changed: ' + path)
            commit = publish(ROOT, selection['paths'], selection['row_edits'], selection['note'],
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
