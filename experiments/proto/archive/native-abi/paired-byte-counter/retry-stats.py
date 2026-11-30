#!/usr/bin/env python3
"""Reload only the four failed byte-counter objects with stock statistics logging."""
import argparse
import importlib.util
import json
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location(
    'wk_prototype_helpers', ROOT / 'tools/eval/whole_image/run.py')
wk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wk)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out.resolve()
    build = out / 'work/stats'
    build.mkdir(exist_ok=False)
    wk.packed(out / 'retry-stats.py.gz', Path(__file__).read_bytes())
    indices = [2, 3, 6, 7]
    for index in indices:
        (build / f'{index}.o').symlink_to(out / 'work' / f'{index}.o')
    rc, raw = wk.invoke(
        ['clang++-18', '-O2', '-static', '-DVERIFIER_LOG_LEVEL=4',
         '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
         HERE / 'loader.cpp', wk.CANONICAL / 'libbpf-current-cc0b.a',
         '-lelf', '-lz', '-lzstd', '-o', build / 'loader'],
        out / 'stats-loader-build.gz')
    if rc:
        raise RuntimeError(raw)
    wk.packed(out / 'stats-loader.gz', (build / 'loader').read_bytes())
    results = wk.guest(build, out, indices, 'paired-byte-counter-stats', 1)
    if set(results) != set(indices):
        raise RuntimeError('missing statistics-only guest records')
    rows = []
    for index in indices:
        row = results[index]
        raw, libbpf = row.pop('verifier_log'), row.pop('libbpf_log')
        wk.packed(out / f'stats-{index}-verifier.txt.gz', raw.encode())
        wk.packed(out / f'stats-{index}-loader.txt.gz', libbpf.encode())
        row['verifier_statistics'] = [line for line in raw.splitlines() if line.startswith('processed ')]
        row['diagnostic'] = wk.verifier_failure(raw)[0] if row['rc'] else 'loaded'
        row['verifier_log_bytes'] = len(raw.encode())
        rows.append(row)
    wk.packed(out / 'stats-results.json.gz', json.dumps(dict(cases=rows), indent=2).encode())
    # Retain originals until the analysis and CSV are pushed.
    with tarfile.open(out / 'derived-work-with-stats.tar.gz', 'w:gz',
                      compresslevel=6, dereference=True) as archive:
        archive.add(out / 'work', arcname='work')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
