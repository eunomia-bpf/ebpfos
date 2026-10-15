#!/usr/bin/env python3
"""Refresh source-kind reports after an already-running frozen observer exits."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
sys.path.insert(1, str(Path(__file__).resolve().parent))
from scheduler_kinds import changes, counts
from publication import submit


def load(directory):
    result = {}
    for path in sorted(directory.glob('functions-*.csv')):
        with path.open() as stream:
            for row in csv.DictReader(stream):
                if row['module'] == 'kernel/sched':
                    result[row['function']] = dict(function=row['function'],
                        compiled=row['compiled'] == 'True',
                        admitted=row['own_body_admitted'] == 'True',
                        closure_complete=row['closure_complete'] == 'True')
    return result


def table(path, rows):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def refresh(output, previous):
    before, after = load(previous), load(output)
    # A partially written cohort cannot supply a source-kind delta.
    delta = changes(before, after)
    if not after:
        raise ValueError('scheduler kind cohort is empty')
    totals = counts(after.values())
    table(output/'admission-gains-by-kind.csv', delta)
    table(output/'function-kinds.csv', totals)
    summary = '; '.join(f"{r['kind']} {r['admitted_gains']}/{r['admitted_losses']}" for r in delta)
    analysis = output/'analysis.md'
    text = analysis.read_text()
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('[Own-body gains/losses by function kind]'):
            lines[i] = ('[Own-body gains/losses by function kind](admission-gains-by-kind.csv): '+
                summary+'. [Source-kind totals](function-kinds.csv) separate generated '
                'tracepoint stubs/dispatch/formatters from scheduler policy. '
                'These reporting categories add no admission or execution credit.')
    analysis.write_text('\n'.join(lines)+'\n')
    selected = [output/'admission-gains-by-kind.csv', output/'function-kinds.csv', analysis]
    status = ROOT/'experiments/wk-whole-kernel/STATUS.md'
    text = status.read_text()
    marker = str((output/'analysis.md').relative_to(ROOT))
    if marker in text:
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if line.startswith('Target **') and marker in line:
                lines[i] = re.sub(r'Own gains/losses: [^.]*\.',
                    'Own gains/losses: '+summary+'.', line)
        status.write_text('\n'.join(lines).rstrip()+'\n')
        selected.append(status)
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, required=True)
    args = parser.parse_args()
    state = json.loads(args.state.read_text())
    while Path('/proc', str(state['pid'])).exists():
        time.sleep(30)
    output = Path(state['output'])
    if not (output/'analysis.md').is_file():
        raise RuntimeError('module observer exited without a completed analysis')
    selected = refresh(output, Path(state['previous_output']))
    submit(ROOT, [str(p.relative_to(ROOT)) for p in selected])
    # Use the existing complete-result publication and retention workflow.
    from followup import wait_for_publication
    evidence = wait_for_publication(state)
    sys.path.insert(0, str(ROOT/'experiments/wk-busybox-open'))
    from publish_scoped import retire_intermediates
    retire_intermediates(Path(state['raw'])/'sched', evidence,
                         build=Path(state['build'])/'sched')
    print('source kinds refreshed; published module intermediates retired', flush=True)


if __name__ == '__main__':
    main()
