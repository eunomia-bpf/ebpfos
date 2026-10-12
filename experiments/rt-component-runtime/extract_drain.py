#!/usr/bin/env python3
"""Extract cold-drain policy observations; never infer real frame enumeration."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args(); run = args.run; out = args.out
    def read(path): return gzip.decompress((run/path).read_bytes()).decode()
    native = read(Path('native/cases.csv.gz')); compiled = read(Path('compiled/cases.csv.gz'))
    assert native == compiled
    cases = list(csv.DictReader(io.StringIO(compiled)))
    verdict = next(csv.DictReader(io.StringIO(read(Path('compiled/verdict.csv.gz')))))
    assert verdict == next(csv.DictReader(io.StringIO(read(Path('native/verdict.csv.gz')))))
    assert verdict['failures'] == '0' and len(cases) == int(verdict['snapshots'])
    assert int(verdict['source_calls']) == sum(row['operation']=='3' for row in cases)
    rows = []
    def add(phase,metric,subject,value,unit,raw):
        rows.append(dict(run=run.name,phase=phase,metric=metric,subject=subject,
                         value=value,unit=unit,raw=str(run/raw)))
    for metric,value in verdict.items(): add('differential',metric,'cold_policy_and_linux_state',value,'count',Path('compiled/verdict.csv.gz'))
    add('differential','differences','complete_snapshots',0,'count',Path('compiled/cases.csv.gz'))
    code = next(csv.DictReader(io.StringIO(read(Path('compiled/code.csv.gz')))))
    for metric,value in code.items(): add('loaded_code',metric,'rt_drain_entry',value,'count',Path('compiled/code.csv.gz'))
    proof = re.search(r'processed (\d+) insns \(limit (\d+)\)',read(Path('compiled/verifier.log.gz')))
    assert proof
    for metric,value in zip(('processed_instructions','instruction_budget'),proof.groups()):
        add('verifier',metric,'complete_test_closure',value,'instructions',Path('compiled/verifier.log.gz'))
    for name in ('idle_cpu_suspended_task','idle_cpu_interrupted_frame','unexamined_suffix',
                 'mutation_during_scan','mutation_before_finish','generation_wrap','all_execution_kinds','large_inventory'):
        for row in cases:
            if row['name']==name and row['operation']=='2':
                for metric in ('result','remaining','blockers','blocked_kinds','finished','error'):
                    add('policy_input',metric,name+'_step_'+row['step'],row[metric],'',Path('compiled/cases.csv.gz'))
    context = json.loads(read(Path('context.json.gz')))
    add('context','image_sha256','l1',context['image_sha256'],'sha256',Path('context.json.gz'))
    publication = Path('publication-plan-commit.diff.gz')
    if (run/publication).exists():
        commit = re.search(r'^commit ([0-9a-f]+)$',read(publication),re.MULTILINE)
        assert commit
        add('publication','plan_row_commit','RT_shared_plan',commit[1][:9],'commit',publication)
    out.mkdir(exist_ok=True)
    with (out/'drain.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=('run','phase','metric','subject','value','unit','raw'),lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    # Full observations are small here; retain both source state and scan state.
    (out/'drain-cases.csv').write_text(compiled)
    for name in ('drain.csv','drain-cases.csv'): assert (out/name).stat().st_size<=1000000
    print(len(cases),'matched snapshots;',len(rows),'key extract rows')


if __name__ == '__main__': main()
