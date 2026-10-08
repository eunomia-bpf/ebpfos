#!/usr/bin/env python3
"""Check final compilation of saved WK callx failures and admitted units."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import resource
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wk-run', type=Path, required=True)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=8)
    args = parser.parse_args()
    # LLVM fatal diagnostics must not leave core dumps on the shared disk.
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    args.out.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.wk_run/'per-function.jsonl.gz', 'rt') as stream:
        rows = [json.loads(line) for line in stream]
    failures = [r for r in rows if r.get('verifier_class') == 'unresolved_indirect_call']
    admitted = [r for r in rows if r['admitted']]
    plugin = args.plugin.resolve()
    (args.out/'diagnostics').mkdir(exist_ok=True)

    def inspect(row):
        data = gzip.decompress((args.wk_run/'units'/f"{row['id']}.bc.gz").read_bytes())
        proc = subprocess.run(['opt', '-load-pass-plugin='+str(plugin),
            '-passes=ebpfos-component-subprograms,verify', '-disable-output', '-'],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        diagnostic = proc.stderr.decode(errors='replace')
        with gzip.open(args.out/'diagnostics'/f"{row['id']}.gz", 'wt') as stream:
            stream.write(diagnostic)
        diagnosed = 'LLVM ERROR: unresolved indirect call target set before BPF code generation' in diagnostic
        return dict(id=row['id'], function=row['function'], admitted_reference=row['admitted'],
            exit_code=proc.returncode, compiler_diagnosed=diagnosed,
            unresolved_calls=diagnostic.count('unresolved indirect call in '))

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        checked = list(pool.map(inspect, failures+admitted))
    rejected = checked[:len(failures)]
    kept = checked[len(failures):]
    summary = dict(wk_reference=str(args.wk_run), callx_failures=len(failures),
        pure_indirect_candidate_failures=sum(r['idiom_candidates'] == ['indirect_call'] for r in failures),
        compiler_diagnosed=sum(r['compiler_diagnosed'] for r in rejected),
        unresolved_calls=sum(r['unresolved_calls'] for r in rejected),
        admitted_reference=len(admitted), admitted_units_passing=sum(r['exit_code'] == 0 for r in kept),
        new_stock_admissions=None, scope='Final LLVM diagnostics only; no KVM execution or new admission claim')
    (args.out/'checked.json').write_text(json.dumps(checked, indent=2)+'\n')
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))
    assert rejected and all(r['compiler_diagnosed'] and r['exit_code'] for r in rejected)
    assert kept and all(r['exit_code'] == 0 for r in kept)


if __name__ == '__main__':
    main()
