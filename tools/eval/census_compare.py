#!/usr/bin/env python3
"""Attribute every changed census row to the change that caused it.

A census's verified count alone cannot say which mechanism moved a row, because
`verified-inputs` re-lowers units whenever inputs/native.vmlinux moves: a kernel
change and a corpus repair always arrive together (record:
census-953-confound-20261118.md). This compares two census directories by
object, program and function and prints each changed row with its old and new full diagnostic, sorted
into the buckets the record defines.

Usage:
  python3 tools/eval/census_compare.py OLD NEW

Read the full diagnostics from the census summary, including combined retries.
For a run in progress, read completed batches. The abbreviated messages in
`entries.csv` are insufficient to compare verifier paths.

A row that keeps its status while its diagnostic changes is the normal shape
of progress: the mechanism let the function past the insn that refused it and
the refusal moved to a later one (rb_erase went from insn 10 to 232 this way).
Those are reported separately from status changes for that reason, not because
they are noise. Only the lines two runs of one unchanged verdict may differ in
are dropped (RUN_VARYING); per-function notes such as 'relies on verifier
option A' can also reorder without a verdict change.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.common import census_diagnostics, retained_json


def diagnostics(directory):
    # Combined retries keep the original batch plans and write corrected
    # verdicts only in the top-level diagnostics.
    try:
        yield from census_diagnostics(directory)
        return
    except FileNotFoundError:
        pass
    progress = directory/'progress.json'
    if progress.is_file():
        batches = [directory/name for name in json.loads(progress.read_text())['completed_batches']]
    else:
        batches = sorted(directory.glob('batch-*'))
    for batch in batches:
        try:
            yield from retained_json(batch/'objects', 'verifications.json')
        except FileNotFoundError:
            # A transport failure can leave a batch without any verdicts.
            continue


def load(directory):
    return {(row['object'], row.get('program', row['function']), row['function']): row
            for row in diagnostics(Path(directory))}


# Text that differs between two runs of the same verdict. Comparing raw
# diagnostics reported 28,502 of 31,693 rows as changed between censuses 934
# and 950; every one of them differed only in one of these lines, or in the
# order the verifier happened to print its per-function notes.
RUN_VARYING = [
    (re.compile(r'^verification time .*$', re.MULTILINE), 'verification time -'),
    (re.compile(r'^processed .*$', re.MULTILINE), 'processed -'),
    (re.compile(r'^stack depth .*$', re.MULTILINE), 'stack depth -'),
    (re.compile(r'^max_states_per_insn .*$', re.MULTILINE), ''),
]


def verdict_text(row):
    """The diagnostic with the lines two runs of one verdict need not share."""
    text = str(row.get('diagnostic') or '')
    for pattern, replacement in RUN_VARYING:
        text = pattern.sub(replacement, text)
    return text.rstrip()


def bucket(old, new):
    """Name the change a row's status transition belongs to."""
    before = verdict_text(old)
    after = verdict_text(new)
    was_str = "'.str." in before
    is_str = "'.str." in after
    if was_str and not is_str:
        return 'corpus: stale .str name repaired'
    if is_str and not was_str:
        return 'corpus: new stale .str name'
    if old['status'] == new['status'] and before != after:
        return 'mechanism: same status, diagnostic changed'
    if old['status'] != new['status']:
        if was_str or is_str:
            return 'corpus: .str text plus a status change'
        return 'mechanism: status changed'
    return 'other'


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    old, new = load(argv[1]), load(argv[2])
    counts = Counter()
    transitions = Counter()
    detail = []
    for name in sorted(set(old) | set(new)):
        if name not in new:
            counts['removed from the new census'] += 1
            continue
        if name not in old:
            counts['new in the new census (by status %s)' % new[name]['status']] += 1
            continue
        if old[name]['status'] == new[name]['status'] and verdict_text(old[name]) == verdict_text(new[name]):
            continue
        counts[bucket(old[name], new[name])] += 1
        transitions[(old[name]['status'], new[name]['status'])] += 1
        detail.append((name, old[name], new[name]))

    print('old verifies %d, new verifies %d'
          % (sum(1 for r in old.values() if r['status'] == 'verified'),
             sum(1 for r in new.values() if r['status'] == 'verified')))
    for key, value in counts.most_common():
        print('%6d  %s' % (value, key))
    print('status transitions:')
    for (a, b), value in transitions.most_common():
        print('   %6d  %s -> %s' % (value, a, b))
    print('changed rows, each by name:')
    for name, a, b in detail:
        obj, program, function = name
        label = obj if program == function else '  '.join(name)
        print('--- %s  %s -> %s' % (label, a['status'], b['status']))
        for label, row in (('old', a), ('new', b)):
            lines = str(row.get('diagnostic') or '').strip().splitlines()
            print('    %s: %s' % (label, lines[-1][:160] if lines else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
