#!/usr/bin/env python3
"""Exercise source completion without hiding changed callee effects/contracts."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess

SOURCE = '''struct node {struct node *next; unsigned value, other;};
__attribute__((noinline)) void helper(struct node *p) {
 while(p) {p->value=1; p=p->next;}
}
void entry(struct node *p) {while(p) {helper(p); p=p->next;}}
'''


from tools.eval.cli import command as evaluation_command

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['compiler', 'reader', 'checker', 'loops', 'source', 'canonical', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[3]
    commands = []

    def command(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=result.args, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    source = out / 'source.c'; source.write_text(SOURCE)
    plain, tagged = out / 'plain.bc', out / 'E.bc'
    command(['clang-18', '-g', '-O1', '-fno-discard-value-names',
             '-emit-llvm', '-c', source, '-o', plain])
    command([args.loops.resolve(), '--input', plain, '--original', plain, '--mode', 'E',
             '--output', tagged, '--report', out / 'loops.jsonl'])
    ir = command(['llvm-dis-18', tagged, '-o', '-'])
    assert 'loop:kernel_protocol' in ir
    field = re.search(r'getelementptr inbounds %struct\.node, ptr [^\n]+, i64 0, i32 1', ir)
    assert field
    variants = {'changed-callee-field': ir.replace(field[0], field[0][:-1] + '2'),
                'unknown-loop-contract': ir.replace('loop:kernel_protocol', 'loop:unknown'),
                'changed-callee-contract': ir.replace('@helper(ptr noundef %p)',
                                                     '@helper(ptr noundef nonnull %p)')}
    assert variants['changed-callee-contract'] != ir
    cases = [('unchanged', plain, True, False), ('E-callee-record', tagged, True, True)]
    for name, text in variants.items():
        path = out / (name + '.ll'); path.write_text(text)
        target = out / (name + '.bc')
        command(['llvm-as-18', path, '-o', target])
        cases.append((name, target, False, True))
    selection = out / 'selection.json'
    selection.write_text(json.dumps([dict(function='entry')]))
    rows = []
    for name, candidate, allowed, retry in cases:
        work = out / name; work.mkdir(); (work / 'compiler').symlink_to(args.compiler.resolve())
        raw = work / 'raw'
        config = dict(source=str(args.source.resolve()), images=str(out),
                      canonical=str(args.canonical.resolve()), selection=str(selection),
                      plain_source=str(plain), tagged_source=str(candidate),
                      reader=str(args.reader.resolve()), checker=str(args.checker.resolve()))
        path = work / 'config.json'; path.write_text(json.dumps(config))
        command([*evaluation_command(root / 'tools/eval/whole_image/scope_loop_replay.py'),
                 '--config', path, '--work', work, '--raw', raw, '--phase', 'effects'])
        initial = json.loads((raw / 'effects-initial.json').read_text())[0]
        final = json.loads((raw / 'effects.json').read_text())[0]
        complete = json.loads((raw / 'effects-source-preparation.json').read_text())['direct_call_closure']
        assert bool(complete) == retry and final['tagged_preparation']['allowed'] == allowed
        assert initial['unchanged_source']['allowed'] and final['unchanged_source']['allowed']
        if retry:
            assert initial['tagged_preparation']['reason'] == 'source_interface_differs'
            assert (raw / 'E-entry-initial-source.bc.gz').is_file()
        rows.append(dict(case=name, initial_allowed=initial['tagged_preparation']['allowed'],
                         allowed=final['tagged_preparation']['allowed'], expected_allowed=allowed,
                         direct_call_closure=bool(complete), passed=True))
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print('source preparation controls:', len(rows))


if __name__ == '__main__':
    main()
