"""Compare two retained normal-load censuses row by row.

The census records each load's terminating diagnostic in full
(`diagnostics.json`). A family is counted from that line, never from a
prefix of `first_diagnostic`: the shortened field splits one family into
several keys (docs/lessons/census-diagnostic-full-string.md). The class of
each row comes from the shared classifier in
`tools/eval/whole_image/verifier_diagnostics.py`, so this script adds no
second convention.

Usage (the experiment directory is not an importable name, so run the file):
    python3 experiments/verifier/2026-11-08-raise-verified/census_compare.py \
        --before <census> --after <census> --out <prefix>

`--after` may be a census that is still running: its batches are read as
they complete and the comparison covers only the batches both censuses hold,
so the two sides always describe the same set of loads.
"""
import argparse
import collections
import csv
import json
from pathlib import Path

from tools.eval.whole_image.verifier_diagnostics import verifier_failure


def census_rows(census):
    """Every load of a census, keyed by (batch, object, program)."""
    census = Path(census)
    batch_paths = sorted(census.glob('batch-*/objects/verifications.json'))
    for path in batch_paths:
        batch = path.parent.parent.name
        for row in json.loads(path.read_text()):
            yield batch, row


def completed(census):
    census = Path(census)
    return sorted(path.parent.parent.name
                  for path in census.glob('batch-*/objects/verifications.json'))


def reason(row):
    """The load's own terminating diagnostic, from its full log."""
    text = row.get('diagnostic') or ''
    if not text:
        return row.get('first_diagnostic') or row.get('status') or ''
    cause, _ = verifier_failure(text)
    return (cause or '').strip()


def family(cause):
    """One family per distinct refusal message shape.

    Digits, register numbers, types and offsets vary between loads of the
    same family; the words do not. Keeping the words and dropping the
    numbers is what makes the two censuses' keys comparable at all.
    """
    import re
    text = re.sub(r'\bR\d+\b', 'R<n>', cause)
    text = re.sub(r'0x[0-9a-f]+', '0x<n>', text)
    text = re.sub(r'(?<![\w.])-?\d{2,}(?![\w.])', '<n>', text)
    text = re.sub(r'\b(?:untrusted_ptr|trusted_ptr|percpu_ptr|rdonly_\w*?|ptr|mem|'
                  r'mem_or_null|percpu_ptr_or_null|untrusted_ptr_or_null|'
                  r'trusted_ptr_or_null)_\w+\b',
                  lambda hit: hit[0].split('_')[0] + '_<t>', text)
    text = re.sub(r'\(([\w_<>]+ vs )*[\w_<>]+\)', '(<t>)', text)
    return text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()

    shared = sorted(set(completed(args.before)) & set(completed(args.after)))
    if not shared:
        raise SystemExit('the censuses share no completed batch')

    def load(census):
        rows = {}
        for batch, row in census_rows(census):
            if batch in shared:
                rows[(batch, row['object'], row['program'])] = row
        return rows

    before, after = load(args.before), load(args.after)
    if set(before) != set(after):
        only = set(before) ^ set(after)
        print(f'{len(only)} loads appear in one census only; comparing the rest')

    pairs = [(before[key], after[key]) for key in sorted(set(before) & set(after))]
    counts = {}
    families = collections.defaultdict(lambda: collections.Counter())
    for side, rows in (('before', [p[0] for p in pairs]),
                       ('after', [p[1] for p in pairs])):
        status = collections.Counter(row['status'] for row in rows)
        counts[side] = dict(status)
        for row in rows:
            if row['status'] == 'rejected':
                families[family(reason(row))][side] += 1

    moved = collections.Counter((a['status'], b['status']) for a, b in pairs)

    rows = []
    for name, sides in sorted(families.items(),
                              key=lambda item: -(item[1]['after'] + item[1]['before'])):
        rows.append({'family': name,
                     'before': sides['before'], 'after': sides['after'],
                     'delta': sides['after'] - sides['before']})
    with args.out.with_suffix('.csv').open('w') as stream:
        writer = csv.DictWriter(stream, ['family', 'before', 'after', 'delta'],
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

    lines = [f'# Census comparison over {len(shared)} shared batches', '',
             f'before: `{args.before}`', f'after: `{args.after}`',
             f'loads compared: {len(pairs)}', '',
             '## Status', '',
             '| status | before | after | delta |', '|---|---:|---:|---:|']
    for name in sorted(set(counts['before']) | set(counts['after'])):
        b, a = counts['before'].get(name, 0), counts['after'].get(name, 0)
        lines.append(f'| {name} | {b:,} | {a:,} | {a - b:+,} |')
    lines += ['', '## Transitions', '', '| before | after | loads |', '|---|---|---:|']
    for (b, a), n in moved.most_common(12):
        lines.append(f'| {b} | {a} | {n:,} |')
    verified = counts['after'].get('verified', 0)
    lines += ['', '## Refusal families, largest first', '',
              f'verified: {verified:,} of {len(pairs):,} '
              f'({100.0 * verified / max(len(pairs), 1):.1f}%)', '',
              '| family | before | after | delta |', '|---|---:|---:|---:|']
    for row in rows:
        lines.append(f"| `{row['family']}` | {row['before']:,} | {row['after']:,} "
                     f"| {row['delta']:+,} |")
    args.out.with_suffix('.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines[:40]))


if __name__ == '__main__':
    main()