#!/usr/bin/env python3
"""A subobject F permission does not widen change-dependent source effects."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

from test_type_authority_subobjects import records

SOURCE = '''struct state {unsigned value,other;};
struct holder {unsigned prefix;struct state item;unsigned suffix;};
int entry(struct state *p,unsigned x){p->value=x&7;return 1;}
unsigned keep_holder(struct holder *p){return p->item.value;}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['fields', 'authority', 'reader', 'checker', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(argv, payload=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, input=payload, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=r.returncode, stdout=r.stdout, stderr=r.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        r.check_returncode(); return r.stdout

    for case, changed, field, allowed in [
        ('same_source', SOURCE, 'value', True),
        ('new_field_same_subobject', SOURCE.replace('p->value=', 'p->other='), 'other', False),
    ]:
        work = out / case; work.mkdir(exist_ok=True)
        for arm, source in [('old', SOURCE), ('new', changed)]:
            prefix = work / arm; prefix.with_suffix('.c').write_text(source)
            run(['clang-18', '-O1', '-g', '-target', 'bpf', '-c', prefix.with_suffix('.c'),
                 '-o', prefix.with_suffix('.o')])
            run(['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                 '-disable-llvm-passes', '-emit-llvm', '-c', prefix.with_suffix('.c'),
                 '-o', prefix.with_suffix('.frontend.bc')])
            run(['opt-18', '-passes=function(sroa,mem2reg,simplifycfg),inferattrs',
                 prefix.with_suffix('.frontend.bc'), '-o', prefix.with_suffix('.bc')])
            run([a.reader.resolve(), '--input', prefix.with_suffix('.bc'), '--function',
                 'entry', '--shared-state', '--differential', '--output',
                 prefix.with_suffix('.model.json')])
        run([a.fields.resolve(), '--input', work / 'old.bc', '--btf', work / 'old.o',
             '--table', work / 'old.scalar.tsv', '--report', work / 'old.sites.tsv',
             '--load-table', work / 'old.fields.tsv', '--write-types', work / 'old.types.tsv'])
        types = records((work / 'old.o').read_bytes())
        holder, _, members = types['holder']; state, _, fields = types['state']
        written = list(csv.DictReader((work / 'old.types.tsv').open(), delimiter='\t'))
        assert {int(r['btf_id']) for r in written if r['function'] == 'entry'} == {state}
        (work / 'request.tsv').write_text('function\tbtf_id\toffset\tsize\n' +
            f'entry\t{holder}\t{members["item"] + fields[field]}\t4\n')
        policy = json.loads(run([a.authority.resolve(), work / 'old.o',
            work / 'old.types.tsv', work / 'old.fields.tsv', work / 'request.tsv',
            work / 'supplemented.tsv', work / 'tiers.csv']))
        effects = json.loads(run([a.checker.resolve()], json.dumps({
            arm: json.loads((work / (arm + '.model.json')).read_text()) for arm in ['old', 'new']})))
        assert policy['added_rows'] == policy['F_functions'] == 1, (case, policy)
        assert effects['allowed'] == allowed, (case, effects)
        rows.append(dict(case=case,authority_rows_added=policy['added_rows'],
            relies_on_F=1,effects_allowed=int(effects['allowed']),passed=1,
            scope='actual C/LLVM source and pre-load metadata; no program execution'))
    with (out / 'results.csv').open('w') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(json.dumps(dict(source_cases=len(rows), passed=True, kvm_runs=0)))


if __name__ == '__main__':
    main()
