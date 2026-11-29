"""Decide, per indexed fix, whether the frozen kernel already contains it.

A fix can only make the verified view differ if the frozen image lacks it. For
each fix that touches a published name, this compares the patch's own changed
lines against the frozen kernel sources: every line the patch adds should be
there and every line it removes should be gone when the fix is in the image.

Short and boilerplate lines (braces, declarations, include lines) occur in
unrelated code, so they are skipped; the longest few distinctive lines are
enough to tell "the fix is here" from "the fix is not here".

The two sides are counted separately (`added` and `removed` columns) and the
added side decides: `in-image` when every added line is present, `absent` when
none is, `partial` otherwise. The removed side is reported but not decisive --
many of these patches were based on newer text than the frozen tree, so a
removed line can be missing because the tree is older, not because the fix is
applied. A deletion-only patch, which has no added line to test, is
`deletion-applied` or `deletion-absent`; one with no measurable line is
`unmeasured`.

    presence.py --index <upstream-index.json> --publication publication-1622.csv \
                --kernel <kernel tree> --out presence.csv
"""
import argparse
import csv
import json
import re
from pathlib import Path

SKIP = re.compile(r'^\s*(?:[{}()]*[;,]?|.*\binclude\b.*)$')
MIN_LEN = 24
PROBE_PER_FILE = 4


def changed_lines(patch_text):
    """Map each touched file to the distinctive lines the patch adds and removes."""
    per_file, current = {}, None
    for line in patch_text.splitlines():
        if line.startswith('diff --git '):
            match = re.search(r' b/(\S+)$', line)
            current = match.group(1) if match else None
            if current:
                per_file.setdefault(current, {'add': [], 'rem': []})
        elif current and line[:1] in '+-' and not line.startswith(('+++', '---')):
            body = line[1:].strip()
            if len(body) >= MIN_LEN and not SKIP.match(body) and not body.startswith('*'):
                per_file[current]['add' if line[0] == '+' else 'rem'].append(' '.join(body.split()))
    return {name: sides for name, sides in per_file.items() if sides['add'] or sides['rem']}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--publication', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    published = {row['function'] for row in csv.DictReader(args.publication.open())}
    cache = {}

    def frozen_lines(path):
        if path not in cache:
            target = args.kernel / path
            cache[path] = {ln.strip() for ln in target.read_text(errors='replace').splitlines()} \
                if target.is_file() else None
        return cache[path]

    rows = []
    for entry in json.loads(args.index.read_text()):
        touched = sorted(set(entry['functions']) & published)
        if not touched:
            continue
        patch_text = Path(entry['patch']).read_text(errors='replace')
        message = patch_text.split('\ndiff --git')[0]
        added = removed = 0
        added_hit = removed_hit = 0
        missing_files = []
        for name, sides in changed_lines(patch_text).items():
            text = frozen_lines(name)
            if text is None:
                missing_files.append(name)
                continue
            for side, lines in sides.items():
                if not lines:
                    continue
                for line in sorted(lines, key=len, reverse=True)[:PROBE_PER_FILE]:
                    # an added line must be present; a removed line must be gone
                    hit = (line in text) if side == 'add' else (line not in text)
                    if side == 'add':
                        added += 1
                        added_hit += hit
                    else:
                        removed += 1
                        removed_hit += hit
        # The added side decides: a patch's own new lines exist in the tree only
        # if the fix is there. The removed side is reported but not decisive --
        # many of these patches were based on newer text than the frozen tree, so
        # a removed line can be absent because the tree is older, not fixed.
        if added:
            if added_hit == added:
                verdict = 'in-image'      # the whole fix is there
            elif added_hit == 0:
                verdict = 'absent'        # none of the fix is there
            else:
                verdict = 'partial'       # some of the fix is there
        elif removed:                      # deletion-only patch, no added lines
            verdict = 'deletion-applied' if removed_hit == removed else 'deletion-absent'
        else:
            verdict = 'unmeasured'
        rows.append(dict(commit=entry['commit'], merged=entry['merged_date'][:10],
                         functions=' '.join(touched), verdict=verdict,
                         added=f'{added_hit}/{added}', removed=f'{removed_hit}/{removed}',
                         absent_files=' '.join(missing_files),
                         refactor='yes' if 'No functional changes' in message else 'no',
                         selftests=' '.join(Path(p).name for p in (entry.get('userspace_test_paths') or []))))
    rows.sort(key=lambda r: (r['merged'], r['commit']))
    columns = ('commit', 'merged', 'functions', 'verdict', 'added', 'removed',
               'refactor', 'selftests', 'absent_files')
    with args.out.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    counts = {}
    for row in rows:
        counts[row['verdict']] = counts.get(row['verdict'], 0) + 1
    print(json.dumps(dict(touching_published=len(rows), verdicts=counts), indent=1))
    for row in rows:
        if row['verdict'] in ('in-image', 'deletion-applied', 'deletion-absent', 'unmeasured'):
            print(f"{row['verdict']:16} {row['commit'][:12]} {row['functions']} "
                  f"added {row['added']} removed {row['removed']} {row['absent_files']}")


if __name__ == '__main__':
    main()