#!/usr/bin/env python3
"""E records may identify the same source, but may not hide another change."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

SOURCE = '''struct node {struct node *next,*alternate;unsigned value;};
unsigned producer=1;
__attribute__((noinline)) unsigned helper(unsigned n){return n+1;}
unsigned entry(struct node *p) {
 unsigned sum=producer;
 while(p){sum+=helper(p->value);p=p->next;}
 return sum;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['reader', 'checker', 'before-checker', 'host', 'loops', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    source = out / 'source.c'
    source.write_text(SOURCE)
    plain, tagged = out / 'plain.bc', out / 'tagged.bc'
    run('compile', ['clang-18', '-g', '-O1', '-fno-discard-value-names',
                    '-emit-llvm', '-c', source, '-o', plain])
    run('tag', [args.loops.resolve(), '--input', plain, '--original', plain,
                '--mode', 'E', '--report', out / 'loops.jsonl', '--output', tagged])
    ir = run('disassemble', ['llvm-dis-18', tagged, '-o', '-'])
    assert 'loop:kernel_protocol' in ir and '!ebpfos.verifier.scope' in ir

    def changed(old, new):
        assert old in ir, old
        return ir.replace(old, new)

    # Keep the original debug/source records while changing the actual IR.
    # A refusal must not depend on a different fixture filename or checksum.
    variants = {
        'changed-helper': changed('add i32 %n, 1', 'add i32 %n, 2'),
        'changed-global': changed('global i32 1,', 'global i32 2,'),
        'changed-loop': changed('icmp eq ptr', 'icmp ne ptr'),
        'changed-argument-contract': changed('@entry(ptr noundef ', '@entry(ptr noundef nonnull '),
        'unknown-loop-contract': changed('loop:kernel_protocol', 'loop:unknown'),
        'mixed-scope-record': changed('!{!"E"}', '!{!"E", !"F"}'),
        'malformed-scope-record': changed('!{!"E"}', '!{i32 1}'),
        'changed-loop-hint': changed('llvm.loop.mustprogress', 'llvm.loop.unroll.disable'),
    }
    partial, count = re.subn(r' !ebpfos\.verifier\.scope !\d+', '', ir)
    assert count == 1
    variants['missing-scope-record'] = partial
    # Duplicate function tags are deliberately outside the recognized form.
    tag = re.search(r'(!\d+) = !\{!"btf_decl_tag", !"loop:kernel_protocol"\}', ir)
    assert tag
    variants['duplicate-loop-contract'] = changed(
        '!{' + tag[1] + '}', '!{' + tag[1] + ', ' + tag[1] + '}')
    layout = re.search(r'!DICompositeType\(tag: DW_TAG_structure_type, name: "node".*size: 192,', ir)
    assert layout
    variants['changed-source-layout'] = changed(layout[0], layout[0].replace('size: 192,', 'size: 256,'))
    location = re.search(r'!DILocation\(line: (\d+), column: (\d+),', ir)
    assert location
    variants['changed-source-location'] = changed(location[0], location[0].replace(
        'line: ' + location[1], 'line: ' + str(int(location[1]) + 1)))
    retained = re.search(r'!DISubprogram\(name: "entry"[^\n]*retainedNodes: !\d+', ir)
    assert retained
    variants['removed-retained-variables'] = changed(
        retained[0], re.sub(r', retainedNodes: !\d+', '', retained[0]))

    models = {}
    for name, path in [('plain', plain), ('tagged', tagged)]:
        target = out / (name + '.model.json')
        run(name + '-read', [args.reader.resolve(), '--input', path, '--function', 'entry',
                            '--shared-state', '--differential', '--output', target])
        models[name] = json.loads(target.read_text())
    for name, text in variants.items():
        path = out / (name + '.ll')
        path.write_text(text)
        bc = out / (name + '.bc')
        run(name + '-assemble', ['llvm-as-18', path, '-o', bc])
        target = out / (name + '.model.json')
        run(name + '-read', [args.reader.resolve(), '--input', bc, '--function', 'entry',
                            '--shared-state', '--differential', '--output', target])
        models[name] = json.loads(target.read_text())

    cases = [('E-record-only', 'plain', 'tagged', True),
             ('remove-E-record-only', 'tagged', 'plain', True)]
    cases += [(name, 'plain', name, False) for name in variants]
    hashes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in [plain, tagged]}
    rows = []
    for name, old, new, allowed in cases:
        payload = json.dumps(dict(old=models[old], new=models[new]))
        before = json.loads(run(name + '-before', [args.before_checker.resolve()], payload))
        after = json.loads(run(name + '-after', [args.checker.resolve()], payload))
        host = json.loads(run(name + '-host', [args.host.resolve()], payload))
        assert after['allowed'] == host['allowed'] == allowed, (name, after, host)
        if allowed:
            assert after['identical_source_except_protocol_record']
            assert not after['identical_ir'] and not after['protocol_progress_proved']
        else:
            assert not after.get('identical_source_except_protocol_record', False)
        rows.append(dict(case=name, before_allowed=before['allowed'], after_allowed=after['allowed'],
                         host_allowed=host['allowed'], reason=after['reason'], passed=True,
                         target_body_execution=False))
    payload = json.dumps(dict(old=models['plain'], new=models['tagged'], extensions=dict(format=999)))
    before = json.loads(run('invalid-extension-before', [args.before_checker.resolve()], payload))
    after = json.loads(run('invalid-extension-after', [args.checker.resolve()], payload))
    host = json.loads(run('invalid-extension-host', [args.host.resolve()], payload))
    assert not after['allowed'] and not host['allowed'], (after, host)
    assert after['reason'] == 'invalid_effect_extension'
    rows.append(dict(case='invalid-extension', before_allowed=before['allowed'], after_allowed=False,
                     host_allowed=False, reason=after['reason'], passed=True, target_body_execution=False))
    assert all(hashlib.sha256(p.read_bytes()).hexdigest() == digest for p, digest in hashes.items())
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), source_inputs_unchanged=True, KVM_runs=0)))


if __name__ == '__main__':
    main()
