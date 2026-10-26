#!/usr/bin/env python3
"""An effects decision cannot transfer a native loop's progress assumption."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

WALK = '''struct node {struct node *next,*alternate;};
unsigned entry(struct node *p){unsigned n=0;while(p){++n;p=p->next;}return n;}
'''
OBSERVED = '''void entry(volatile unsigned *p){while(*p){}}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'reader', 'checker', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv, data=None):
        argv = list(map(str, argv)); result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(argv=argv, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode(); return result.stdout

    rows = []
    for name, before, after, effects_allowed, E_declared in [
        ('same_walk', WALK, WALK, True, True),
        ('different_link_field', WALK, WALK.replace('p=p->next', 'p=p->alternate'), True, False),
        ('different_observed_exit', OBSERVED, OBSERVED.replace('while(*p)', 'while(*p!=2)'), False, False),
    ]:
        work = out / name; work.mkdir(exist_ok=True)
        for arm, source in [('old', before), ('new', after)]:
            (work / (arm + '.c')).write_text(source)
            run(['clang-18', '-g', '-O1', '-fno-discard-value-names', '-Xclang',
                 '-disable-llvm-passes', '-emit-llvm', '-c', work / (arm + '.c'),
                 '-o', work / (arm + '.frontend.bc')])
            run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', work / (arm + '.frontend.bc'),
                 '-o', work / (arm + '.bc')])
            run([args.reader.resolve(), '--input', work / (arm + '.bc'), '--function',
                 'entry', '--shared-state', '--differential', '--output', work / (arm + '.model.json')])
        effects = json.loads(run([args.checker.resolve()], json.dumps(dict(
            old=json.loads((work / 'old.model.json').read_text()),
            new=json.loads((work / 'new.model.json').read_text())))))
        run([args.tool.resolve(), '--input', work / 'new.bc', '--original', work / 'old.bc',
             '--mode', 'E', '--report', work / 'contract.jsonl', '--output', work / 'E.bc'])
        entry = next(r for r in map(json.loads, (work / 'contract.jsonl').read_text().splitlines())
                     if r['function'] == 'entry')
        assert effects['allowed'] == effects_allowed, (name, effects)
        assert entry['E_declared'] == E_declared, (name, entry)
        assert entry['E_candidate'], (name, entry)
        rows.append(dict(case=name,effects_allowed=int(effects_allowed),
            native_progress_preserved=int(entry['native_progress_preserved']),
            E_declared=int(E_declared),passed=1,
            scope='source decisions only; no changed body execution or admission'))
    work = out / 'existing_contract_changed'; work.mkdir(exist_ok=True)
    source = WALK.replace('unsigned entry(', '__attribute__((btf_decl_tag("loop:kernel_protocol"))) unsigned entry(')
    source = source.replace('p=p->next', 'p=p->alternate')
    (work / 'source.c').write_text(source)
    run(['clang-18', '-g', '-O1', '-fno-discard-value-names', '-Xclang',
         '-disable-llvm-passes', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'frontend.bc'])
    run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', work / 'frontend.bc', '-o', work / 'source.bc'])
    argv = [str(args.tool.resolve()), '--input', str(work / 'source.bc'),
            '--original', str(out / 'same_walk/old.bc'), '--mode', 'E',
            '--report', str(work / 'contract.jsonl'), '--output', str(work / 'E.bc')]
    refused = subprocess.run(argv, capture_output=True, text=True)
    (work / 'refusal.json').write_text(json.dumps(dict(argv=argv,exit=refused.returncode,
        stdout=refused.stdout,stderr=refused.stderr),indent=2))
    assert refused.returncode != 0 and 'does not match native source' in refused.stderr
    rows.append(dict(case='existing_contract_changed',effects_allowed='',
        native_progress_preserved=0,E_declared=0,passed=1,
        scope='changed pre-existing contract refused; no output or load'))
    with (out / 'results.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=True, kvm_runs=0)))


if __name__ == '__main__':
    main()
