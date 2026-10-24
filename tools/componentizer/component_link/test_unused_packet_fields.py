#!/usr/bin/env python3
"""Keep unused packet addresses independent of unavailable pointee layouts."""
import argparse
import gzip
import json
import os
import re
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'abi', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--plugin', type=Path)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    checks = []

    def run(label, command, env=None):
        command = list(map(str, command))
        q = subprocess.run(command, capture_output=True, env=env)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=command, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        assert q.returncode == 0, (label, q.stderr.decode())
        return q.stdout.decode()

    for count in [2, 6]:
        stem = 'args' + str(count)
        scalars = ','.join('long a' + str(i) for i in range(count - 1))
        names = ','.join('a' + str(i) for i in range(count - 1))
        native = ('struct hidden;\nlong root(' + scalars +
                  ',struct hidden *ignored){return a0;}\n')
        (out / (stem + '-native.c')).write_text(native + 'int main(void){return 0;}\n')
        run(stem + '-native', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
                              '-fno-pie', '-no-pie', out / (stem + '-native.c'), '-o', out / stem])
        run(stem + '-btf', ['pahole', '-J', out / stem])
        # Only the first scalar stays in a register. Other native words are
        # compiler-private packet fields, including the opaque final address.
        for case, body, expected in [
            ('unused', 'return a0;', 'registers_restored'),
            ('read', 'return a0+*(volatile long*)p->word[' + str(count - 2) + '];',
             'address_field_layout'),
            ('wrong-name', 'return a0;', 'source_prototype_layout'),
        ]:
            label = stem + '-' + case
            source = ('struct hidden;struct frame {unsigned long word[' + str(count - 1) + '];};\n'
                      'long logical(' + scalars + ',struct hidden *ignored){return a0;}\n'
                      'long root(long a0,const struct frame *p){' + body + '}\n')
            (out / (label + '.c')).write_text(source)
            run(label + '-compile', ['clang-18', '-g', '-O1', '-fno-eliminate-unused-debug-types',
                                    '-emit-llvm', '-c', out / (label + '.c'), '-o', out / (label + '.bc')])
            text = run(label + '-dis', ['llvm-dis-18', out / (label + '.bc'), '-o', '-'])
            definition = next(x for x in text.splitlines() if x.startswith('define ') and '@logical(' in x)
            scope = re.search(r'!dbg !(\d+)', definition)[1]
            node = next(x for x in text.splitlines() if x.startswith('!' + scope + ' ='))
            signature = re.search(r'type: !(\d+)', node)[1]
            descriptor = 'r0,;' + ''.join(str(i) + ':i64;' for i in range(1, count))
            text = '\n'.join(x.replace('readnone', 'readonly')
                             .replace(' !dbg', ' "ebpfos.scalar-tail"="' + descriptor + '" !dbg')
                             .replace(' {', ' !ebpfos.source.value-abi !99999 {')
                             if x.startswith('define ') and '@root(' in x else
                             x.replace('define ', 'define internal ', 1)
                             if x.startswith('define ') and '@logical(' in x else x
                             for x in text.splitlines()) + '\n!99999 = !{!' + signature + '}\n'
            if case == 'wrong-name':
                text = text.replace('name: "hidden"', 'name: "different"')
            (out / (label + '.ll')).write_text(text)
            run(label + '-assemble', ['llvm-as-18', out / (label + '.ll'), '-o', out / (label + '.bc')])
            run(label + '-dce', ['opt-18', '-passes=globaldce', out / (label + '.bc'), '-o', out / (label + '.bc')])
            original = run(label + '-input-dis', ['llvm-dis-18', out / (label + '.bc'), '-o', '-'])
            (out / 'members').write_text('root\n')
            for arm, tool in [('before', a.before), ('after', a.after)]:
                result = out / (label + '-' + arm + '.bc')
                report = result.with_suffix('.json')
                run(label + '-' + arm, [tool.resolve(), out / (label + '.bc'), out / stem,
                                       out / 'members', result, report])
                row = json.loads(report.read_text())[0]
                wanted = 'address_field_layout' if case == 'unused' and arm == 'before' else expected
                assert row['status'] == wanted, (label, arm, row)
                if wanted != 'registers_restored':
                    actual = run(label + '-' + arm + '-dis', ['llvm-dis-18', result, '-o', '-'])
                    assert actual.splitlines()[1:] == original.splitlines()[1:]
                else:
                    run(label + '-abi', [a.abi.resolve(), result, out / stem,
                                        out / 'members', out / (label + '-abi.json')])
                    oracle = native + 'struct hidden {long value;};\nlong replacement(' + scalars + ',struct hidden *ignored);\n'
                    oracle += ('int main(void){struct hidden h={37};for(long i=-512;i<512;++i){'
                               'long a0=i;' + ''.join('long a' + str(j) + '=i*' + str(j + 3) + ';'
                                                     for j in range(1, count - 1)) +
                               'if(root(' + names + ',&h)!=replacement(' + names + ',&h)||h.value!=37)return 1;'
                               'if(root(' + names + ',0)!=replacement(' + names + ',0))return 2;}return 0;}\n')
                    (out / (label + '-oracle.c')).write_text(oracle)
                    renamed = run(label + '-host-dis', ['llvm-dis-18', result, '-o', '-']).replace('@root(', '@replacement(')
                    (out / (label + '-host.ll')).write_text(renamed)
                    run(label + '-host-build', ['clang-18', '-O2', out / (label + '-host.ll'),
                                               out / (label + '-oracle.c'), '-o', out / (label + '-host')])
                    run(label + '-host', [out / (label + '-host')])
                    run(label + '-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                                        result, '-o', result.with_suffix('.o')])
                checks.append(dict(case=label, arm=arm, status=row['status']))
            if a.plugin:
                report = json.loads(run(label + '-automatic', ['opt-18', '-mtriple=bpf',
                    '-load-pass-plugin=' + str(a.plugin.resolve()),
                    '-passes=ebpfos-native-register-arguments,verify', out / (label + '.bc'),
                    '-o', out / (label + '-automatic.bc')],
                    env=dict(os.environ, EBPFOS_TYPE_BTF=str(out / stem))))
                assert report['native_register_arguments'] == int(expected == 'registers_restored'), report
                assert report['functions'][0]['status'] == expected, report
                checks.append(dict(case=label, arm='automatic', status=expected))
    (out / 'summary.json').write_text(json.dumps(dict(checks=checks, host_pairs=4096,
                                                    mismatches=0, kvm=False), indent=2) + '\n')
    print(str(len(checks)) + ' ABI controls; 4096 host return/state pairs; two BPF objects emitted; no KVM')


if __name__ == '__main__':
    main()
