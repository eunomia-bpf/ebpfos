"""Compare source effects before publishing native or eBPF versions.

This stage checks a conservative source effect description. It neither loads
code nor establishes the complete shared-state invariant of an algorithm.
Shared-state checks match source IR and resolve only change-dependent effects.
"""
import argparse
import csv
import gzip
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from verifier.tools.componentizer.effects.contract import compare as compare_contract


def compare(old, new, extensions=None, *, cache_root=None):
    return compare_contract(old, new, extensions, cache_root=cache_root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--complete-effects', action='store_true', help='legacy complete effect descriptions for retained controls')
    parser.add_argument('--shared-state', action='store_true',
                        help='compare storage effects and helper returns while allowing integer entry return changes')
    parser.add_argument('--linux-primitives', action='store_true',
                        help='assume stock Linux lock, RCU read-side and file-reference primitive contracts')
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--plan', type=Path,
                        help='complete functions list and per-function old/new source IR; supports separate translation units')
    inputs.add_argument('--old', type=Path, action='append',
                        help='source IR of a co-running version; repeat for every version')
    parser.add_argument('--new', type=Path)
    for name in ['reader', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--function', action='append',
                        help='export being rebound; repeat for the complete proposed batch')
    parser.add_argument('--extensions', type=Path,
                        help='JSON mapping export names to declared existing-store range extensions')
    parser.add_argument('--cache-root', type=Path)
    args = parser.parse_args()
    if args.plan:
        if args.new or args.function or args.extensions:
            parser.error('--plan supplies its functions, sources and extensions')
        from verifier.runtime.link.compatibility_batch import SourceBatches
        batches = SourceBatches(args.reader, args.out, shared=args.shared_state,
                                linux_primitives=args.linux_primitives, differential=not args.complete_effects,
                                cache_root=args.cache_root)
        data = args.plan.read_bytes()
        if args.plan.suffix == '.gz':
            data = gzip.decompress(data)
        result = batches.check(json.loads(data), base=args.plan.resolve().parent)
        print(json.dumps(dict(allowed=result['allowed'], functions=len(result['functions']), output=str(args.out))))
        if not result['allowed']:
            raise SystemExit(1)
        return
    if not args.new or not args.function:
        parser.error('--old requires --new and --function')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    outcomes = []
    commands = []
    extensions = json.loads(args.extensions.read_text()) if args.extensions else {}
    for index, name in enumerate(dict.fromkeys(args.function)):
        reports = []
        inputs = [('new', args.new), *[(f'old-{i}', path) for i, path in enumerate(args.old)]]
        for label, source in inputs:
            destination = out/f'{index}-{label}.json'
            command = [str(args.reader.resolve()), '--input', str(source.resolve()),
                       '--function', name, '--output', str(destination)]
            if args.shared_state:
                command.append('--shared-state')
                if not args.complete_effects:command.append('--differential')
            if args.linux_primitives:command.append('--linux-primitives')
            result = subprocess.run(command, capture_output=True, text=True)
            commands.append(dict(argv=command, rc=result.returncode,
                                 stdout=result.stdout, stderr=result.stderr))
            (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
            if result.returncode:
                reports.append(None)
            else:
                reports.append(json.loads(destination.read_text()))
        comparisons = [(compare(old, reports[0], extensions.get(name), cache_root=args.cache_root) if old is not None and reports[0] is not None
                        else dict(allowed=False, reason='source_reader_failed', differences=[]))
                       for old in reports[1:]]
        refused = next((row for row in comparisons if not row['allowed']), None)
        verdict = dict(refused or comparisons[0], co_running=comparisons)
        outcomes.append(dict(function=name, **verdict))
    # One refused export refuses the whole proposed batch. No kernel selection
    # or code loading occurs in this preflight, including on a partial match.
    allowed = all(row['allowed'] for row in outcomes)
    success = ('source_effects_extended' if any(r.get('extension_used') for r in outcomes) else
               'source_effects_within_contract' if any(r['reason'] in ('source_effects_within_contract','differential_effects_within_contract') for r in outcomes)
               else 'source_effects_equal')
    receipt = dict(allowed=allowed, reason=success if allowed else 'batch_refused',
                   functions=outcomes, compared_versions=len(args.old),
                   declared_extensions=extensions,
                   scope='caller-supplied co-running sources; no live registry or algorithm invariant proof')
    (out/'comparison.json').write_text(json.dumps(receipt, indent=2)+'\n')
    with (out/'results.csv').open('w', newline='') as stream:
        table = csv.writer(stream, lineterminator='\n')
        table.writerow(['function', 'source_effects_equal', 'source_effects_within_contract', 'batch_allowed', 'reason', 'differences'])
        for row in outcomes:
            table.writerow([row['function'], int(row['allowed'] and row['reason'] == 'source_effects_equal'), int(row['allowed']), int(allowed),
                            row['reason'], len(row['differences'])])
    print(json.dumps(dict(allowed=allowed, functions=len(outcomes), output=str(out))))
    if not allowed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
