#!/usr/bin/env python3
"""A loop's unchanged body does not preserve its source progress dependencies."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

SOURCE = '''struct node {struct node *next;};
static struct node end={0};static struct node head={&end};
unsigned entry(void){struct node *p=&head;unsigned n=0;while(p){++n;p=p->next;}return n;}
'''
HELPER = SOURCE.replace('unsigned entry(',
    '__attribute__((noinline)) void helper(void){end.next=0;}\nunsigned entry(').replace(
        'while(p){++n;', 'while(p){helper();++n;')
PRODUCER = '''volatile unsigned ready;
void producer(void){ready=0;}
void entry(void){while(ready){}}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'before-tool', 'reader', 'checker', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(argv, data=None, expected=0):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(argv=argv, exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert result.returncode == expected, commands[-1]
        return result.stdout

    for name, before, after, keep, effects_expected in [
        ('same_source', SOURCE, SOURCE, True, True),
        ('cyclic_initializer', SOURCE, SOURCE.replace('end={0}', 'end={&end}'), False, True),
        ('changed_helper', HELPER, HELPER.replace('end.next=0', 'end.next=&end'), False, False),
        ('changed_producer', PRODUCER, PRODUCER.replace('ready=0', 'ready=1'), False, True),
        ('unrelated_edit_withheld', SOURCE + 'unsigned unrelated(void){return 1;}\n',
            SOURCE + 'unsigned unrelated(void){return 2;}\n', False, True),
    ]:
        work = out / name; work.mkdir(exist_ok=True)
        for arm, text in [('old', before), ('new', after)]:
            (work / (arm + '.c')).write_text(text)
            run(['clang-18', '-g', '-O1', '-fno-discard-value-names', '-Xclang',
                 '-disable-llvm-passes', '-emit-llvm', '-c', work / (arm + '.c'),
                 '-o', work / (arm + '.frontend.bc')])
            run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', work / (arm + '.frontend.bc'),
                 '-o', work / (arm + '.bc')])
            run([args.reader.resolve(), '--input', work / (arm + '.bc'), '--function', 'entry',
                 '--shared-state', '--differential', '--output', work / (arm + '.json')])
        effects = json.loads(run([args.checker.resolve()], json.dumps({
            arm: json.loads((work / (arm + '.json')).read_text()) for arm in ['old', 'new']})))
        assert effects['allowed'] == effects_expected, (name, effects)
        verdicts = []
        for label, tool in [('before', args.before_tool), ('after', args.tool)]:
            run([tool.resolve(), '--input', work / 'new.bc', '--original', work / 'old.bc',
                 '--mode', 'E', '--report', work / (label + '.jsonl'),
                 '--output', work / (label + '.bc')])
            entry = next(row for row in map(json.loads, (work / (label + '.jsonl')).read_text().splitlines())
                         if row['function'] == 'entry')
            assert entry['E_candidate'] and entry['instructions_unchanged'], (name, entry)
            verdicts.append(entry)
        assert verdicts[0]['E_declared'], (name, verdicts[0])
        assert verdicts[1]['E_declared'] == keep, (name, verdicts[1])
        rows.append(dict(case=name, before_E=1, after_E=int(keep),
            effects_allowed=int(effects['allowed']), passed=1, kvm_runs=0))
        if not keep:
            # A previously emitted contract must also fail when the original
            # module no longer matches; checking only new declarations is insufficient.
            run([args.tool.resolve(), '--input', work / 'before.bc', '--original', work / 'old.bc',
                 '--mode', 'E', '--report', work / 'existing.jsonl',
                 '--output', work / 'existing.bc'], expected=3)
            assert 'does not match native source' in commands[-1]['stderr']
            assert not (work / 'existing.bc').exists()
            rows.append(dict(case=name + '_existing_contract', before_E=1, after_E=0,
                effects_allowed='', passed=1, kvm_runs=0))
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=True, kvm_runs=0)))


if __name__ == '__main__':
    main()
