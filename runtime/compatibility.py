"""Compare source effects before publishing native or eBPF versions.

This stage checks a conservative source effect description. It neither loads
code nor establishes the complete shared-state invariant of an algorithm.
Unknown effects refuse even when both descriptions contain the same unknown.
"""
import argparse
import csv
import gzip
import json
import subprocess
from pathlib import Path


def differences(old, new, path=''):
    if type(old) is not type(new):
        yield dict(path=path, old=old, new=new)
    elif isinstance(old, dict):
        for key in sorted(old.keys() | new.keys()):
            if key not in old or key not in new:
                yield dict(path=path+'/'+key, old=old.get(key), new=new.get(key))
            else:
                yield from differences(old[key], new[key], path+'/'+key)
    elif isinstance(old, list):
        if len(old) != len(new):
            yield dict(path=path+'/length', old=len(old), new=len(new))
        for index, (a, b) in enumerate(zip(old, new)):
            yield from differences(a, b, path+'/'+str(index))
    elif old != new:
        yield dict(path=path, old=old, new=new)


def compare(old, new):
    if old.get('format') != 1 or new.get('format') != 1:
        return dict(allowed=False, reason='unsupported_effect_format', differences=[])
    if not old.get('complete') or not new.get('complete'):
        return dict(allowed=False, reason='unresolved_source_effects',
                    unresolved_old=old.get('unresolved', []),
                    unresolved_new=new.get('unresolved', []), differences=[])
    changed = list(differences(old, new))
    return dict(allowed=not changed, reason='source_effects_differ' if changed else 'source_effects_equal',
                differences=changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shared-state', action='store_true',
                        help='compare storage effects and helper returns while allowing integer entry return changes')
    parser.add_argument('--linux-primitives', action='store_true',
                        help='assume stock Linux lock, RCU read-side and file-reference primitive contracts')
    parser.add_argument('--old', type=Path, action='append', required=True,
                        help='source IR of a co-running version; repeat for every version')
    for name in ['new', 'reader', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--function', action='append', required=True,
                        help='export being rebound; repeat for the complete proposed batch')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    outcomes = []
    commands = []
    for index, name in enumerate(dict.fromkeys(args.function)):
        reports = []
        inputs = [('new', args.new), *[(f'old-{i}', path) for i, path in enumerate(args.old)]]
        for label, source in inputs:
            destination = out/f'{index}-{label}.json'
            command = [str(args.reader.resolve()), '--input', str(source.resolve()),
                       '--function', name, '--output', str(destination)]
            if args.shared_state:command.append('--shared-state')
            if args.linux_primitives:command.append('--linux-primitives')
            result = subprocess.run(command, capture_output=True, text=True)
            commands.append(dict(argv=command, rc=result.returncode,
                                 stdout=result.stdout, stderr=result.stderr))
            (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
            if result.returncode:
                reports.append(None)
            else:
                reports.append(json.loads(destination.read_text()))
        comparisons = [(compare(old, reports[0]) if old is not None and reports[0] is not None
                        else dict(allowed=False, reason='source_reader_failed', differences=[]))
                       for old in reports[1:]]
        refused = next((row for row in comparisons if not row['allowed']), None)
        verdict = dict(refused or comparisons[0], co_running=comparisons)
        outcomes.append(dict(function=name, **verdict))
    # One refused export refuses the whole proposed batch. No kernel selection
    # or code loading occurs in this preflight, including on a partial match.
    allowed = all(row['allowed'] for row in outcomes)
    receipt = dict(allowed=allowed, reason='source_effects_equal' if allowed else 'batch_refused',
                   functions=outcomes, compared_versions=len(args.old),
                   scope='caller-supplied co-running sources; no live registry or algorithm invariant proof')
    (out/'comparison.json').write_text(json.dumps(receipt, indent=2)+'\n')
    with (out/'results.csv').open('w', newline='') as stream:
        table = csv.writer(stream, lineterminator='\n')
        table.writerow(['function', 'source_effects_equal', 'batch_allowed', 'reason', 'differences'])
        for row in outcomes:
            table.writerow([row['function'], int(row['allowed']), int(allowed),
                            row['reason'], len(row['differences'])])
    print(json.dumps(dict(allowed=allowed, functions=len(outcomes), output=str(out))))
    if not allowed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
