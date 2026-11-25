#!/usr/bin/env python3
"""Rewrite hunk headers of the request-lease patches so their line counts match
their bodies, and prove every patch still applies to the frozen kernel tree.

The patches are edited by hand (a field moves, a call goes through an accessor),
which leaves the `@@ -a,b +c,d @@` counts stale. This recomputes the counts from
the bodies -- start lines are kept, because a body edit never moves the hunk's
starting position in the original file -- then applies each patch to a scratch
index built from the kernel commit so a mismatch is caught here and not by the
producer.

Usage:
  recount-patches.py --kernel /workspaces/repository/kernel [--check]
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

PATCHES = [
    'request-deadline-block.patch',
    'request-receive-wakeup.patch',
    'request-lease-setter.patch',
    'request-pagecache.patch',
]
HUNK = re.compile(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)')


def recount(path):
    lines = path.read_text().splitlines()
    out, index, changed = [], 0, 0
    while index < len(lines):
        line = lines[index]
        match = HUNK.match(line)
        if not match:
            out.append(line)
            index += 1
            continue
        jndex = index + 1
        body = []
        while jndex < len(lines) and not lines[jndex].startswith(('@@', 'diff --git')):
            body.append(lines[jndex])
            jndex += 1
        old = sum(1 for b in body if b[:1] in (' ', '-'))
        new = sum(1 for b in body if b[:1] in (' ', '+'))
        header = f'@@ -{match.group(1)},{old} +{match.group(3)},{new} @@{match.group(5)}'
        if header != line:
            changed += 1
        out.append(header)
        out.extend(body)
        index = jndex
    path.write_text('\n'.join(out) + '\n')
    return changed


def applies(kernel, patch, index_file):
    env = {'GIT_INDEX_FILE': index_file}
    subprocess.run(['git', 'read-tree', 'HEAD'], cwd=kernel, env=env, check=True)
    result = subprocess.run(
        ['git', 'apply', '--cached', '--whitespace=nowarn', str(patch)],
        cwd=kernel, env=env, capture_output=True, text=True)
    return result.returncode == 0, (result.stderr or '').strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--kernel', default='/workspaces/repository/kernel')
    parser.add_argument('--check', action='store_true',
                        help='only verify that the patches apply')
    args = parser.parse_args()
    here = pathlib.Path(__file__).resolve().parent
    scratch = tempfile.mkdtemp(prefix='recount-')
    index_file = str(pathlib.Path(scratch) / 'index')
    failures = 0
    try:
        for name in PATCHES:
            path = here / name
            if not args.check:
                print(f'{name}: {recount(path)} hunk headers recounted')
            ok, error = applies(args.kernel, path, index_file)
            print(f'{name}: {"applies" if ok else "FAILS " + error}')
            failures += 0 if ok else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())