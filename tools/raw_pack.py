#!/usr/bin/env python3
"""Compress finished raw directories in place with xz -1, leaving a .PACKED.md.

Coordinator 2026-11-25 10:15 UTC: compress the closed parts of the lane's raw
directories, files of 64 KiB or more, a .PACKED.md beside them, keeping what
case 3 and the retirement work still read. Restore with `unxz -r`.

Already-compressed files (*.zst, *.xz, *.gz, *.bz2, *.zip) are skipped: they are
the producer's own archives and re-compressing them costs CPU for nothing.
"""
import argparse
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ARCHIVE_SUFFIXES = ('.zst', '.xz', '.gz', '.bz2', '.z', '.zip', '.xz.tmp')


def candidates(root, skip_names, min_bytes):
    for path in sorted(Path(root).rglob('*')):
        if not path.is_file() or path.is_symlink():
            continue
        if '.PACKED' in path.name or path.name.endswith(ARCHIVE_SUFFIXES):
            continue
        rel = path.relative_to(root).parts
        if any(part in skip_names for part in rel[:-1]):
            continue
        try:
            if path.stat().st_size < min_bytes:
                continue
        except OSError:
            continue
        yield path


def pack(path, threshold):
    try:
        before = path.stat().st_size
        subprocess.run(['xz', '-1', '-T1', '-f', str(path)], check=True)
        after = path.with_name(path.name + '.xz').stat().st_size
    except (OSError, subprocess.CalledProcessError) as error:
        return ('failed', path, 0, 0, str(error))
    if before and (after / before) > threshold:
        # Keep the original when compression wins little; drop the archive.
        subprocess.run(['unxz', '-f', str(path.with_name(path.name + '.xz'))], check=False)
        return ('kept', path, before, after, 'compression ratio above threshold')
    return ('packed', path, before, after, '')


def main():
    P = argparse.ArgumentParser()
    P.add_argument('--root', action='append', required=True)
    P.add_argument('--skip-name', action='append', default=[])
    P.add_argument('--min-bytes', type=int, default=65536)
    P.add_argument('--ratio-threshold', type=float, default=0.9)
    P.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    P.add_argument('--apply', action='store_true')
    a = P.parse_args()

    for root in a.root:
        files = list(candidates(root, set(a.skip_name), a.min_bytes))
        total = sum(p.stat().st_size for p in files)
        print('%s: %d files, %.2f GB before' % (root, len(files), total / 1e9))
        if not a.apply:
            continue
        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            results = list(pool.map(lambda p: pack(p, a.ratio_threshold), files))
        packed = [r for r in results if r[0] == 'packed']
        kept = [r for r in results if r[0] == 'kept']
        failed = [r for r in results if r[0] == 'failed']
        saved = sum(b - af for _, _, b, af, _ in packed)
        print('  packed %d, kept %d, failed %d, saved %.2f GB'
              % (len(packed), len(kept), len(failed), saved / 1e9))
        for _, path, _, _, why in failed[:5]:
            print('  FAILED %s: %s' % (path, why))
        note = Path(root) / '.PACKED.md'
        lines = ['# Raw compressed in place, files of %d bytes or more, xz -1.'
                 % a.min_bytes,
                 '',
                 'coordinator 2026-11-25 10:15 UTC: close the finished raw directories',
                 'until /workspaces has 25 GB free; keep what case 3 and the retirement',
                 'work still read. Restore with `unxz -r` in this directory.',
                 '',
                 'packed %d files, kept %d (ratio above %.2f), failed %d, saved %.2f GB.'
                 % (len(packed), len(kept), a.ratio_threshold, len(failed), saved / 1e9)]
        if kept:
            lines += ['', 'Kept as-is (compression ratio above threshold):']
            lines += ['- %s' % p.relative_to(root) for _, p, _, _, _ in kept[:40]]
        if failed:
            lines += ['', 'Failed (still the original file):']
            lines += ['- %s' % p.relative_to(root) for _, p, _, _, _ in failed[:40]]
        note.write_text('\n'.join(lines) + '\n')
        print('  wrote %s' % note)


if __name__ == '__main__':
    main()