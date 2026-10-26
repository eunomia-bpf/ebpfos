#!/usr/bin/env python3
"""Source-type authority and change-dependent effects remain separate checks."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

SOURCE = '''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x){p->value=x&7;return 1;}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['fields', 'authority', 'reader', 'checker', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(argv=argv, exit=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result.stdout

    rows = []
    for case, original, changed, expected_F, expected_effects in [
        ('unchanged', SOURCE, SOURCE, False, True),
        ('new_field_same_type', SOURCE, SOURCE.replace('p->value=', 'p->other='), True, False),
        ('dynamic_original', SOURCE.replace('p->value=', 'p[x].value='),
         SOURCE.replace('p->value=', 'p->other='), True, False),
    ]:
        work = out / case; work.mkdir(exist_ok=True)
        for arm, source in [('old', original), ('new', changed)]:
            prefix = work / arm; prefix.with_suffix('.c').write_text(source)
            run(['clang-18', '-O1', '-g', '-target', 'bpf', '-c', prefix.with_suffix('.c'),
                 '-o', prefix.with_suffix('.o')])
            run(['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                 '-disable-llvm-passes', '-emit-llvm', '-c', prefix.with_suffix('.c'),
                 '-o', prefix.with_suffix('.frontend.bc')])
            run(['opt-18', '-passes=function(sroa,mem2reg,simplifycfg),inferattrs',
                 prefix.with_suffix('.frontend.bc'), '-o', prefix.with_suffix('.bc')])
            run([args.fields.resolve(), '--input', prefix.with_suffix('.bc'),
                 '--btf', work / 'old.o', '--table', prefix.with_suffix('.scalar.tsv'),
                 '--report', prefix.with_suffix('.sites.tsv'),
                 '--load-table', prefix.with_suffix('.fields.tsv'),
                 '--write-types', prefix.with_suffix('.types.tsv')])
            run([args.reader.resolve(), '--input', prefix.with_suffix('.bc'), '--function',
                 'entry', '--shared-state', '--differential', '--output', prefix.with_suffix('.model.json')])
        policy = json.loads(run([args.authority.resolve(), work / 'old.types.tsv',
            work / 'old.fields.tsv', work / 'new.fields.tsv', work / 'supplemented.tsv',
            work / 'tiers.csv']))
        effects = json.loads(run([args.checker.resolve()], json.dumps(dict(
            old=json.loads((work / 'old.model.json').read_text()),
            new=json.loads((work / 'new.model.json').read_text())))))
        assert bool(policy['F_functions']) == expected_F, (case, policy)
        assert effects['allowed'] == expected_effects, (case, effects)
        assert (not expected_F or policy['added_rows'] > 0)
        rows.append(dict(case=case,authority_rows_added=policy['added_rows'],
            relies_on_F=int(expected_F),effects_allowed=int(effects['allowed']),
            passed=1,scope='source and pre-load metadata; no admission or execution claim'))
    with (out / 'results.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(source_cases=len(rows), passed=True, kvm_runs=0)))


if __name__ == '__main__':
    main()
