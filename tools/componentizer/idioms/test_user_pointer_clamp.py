#!/usr/bin/env python3
"""Host x86/LLVM clipping diagnostics; no user-memory execution claim."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    fixture = (here / 'user_pointer_clamp_fixture.ll').read_text()
    (out / 'before.ll').write_text(fixture)
    (out / 'native.ll').write_text(fixture.replace('@clamp_', '@native_clamp_'))
    base = fixture[:fixture.index('define ptr @clamp_ptr')] + fixture[
        fixture.index('define ptr @clamp_ptr'):fixture.index('define i64 @clamp_word')]
    controls = {
        'signed': ('cmova $1,$0', 'cmovg $1,$0'),
        'equal': ('cmova $1,$0', 'cmovae $1,$0'),
        'reversed': ('cmp $1,$0', 'cmp $0,$1'),
        'extra': ('cmova $1,$0', 'cmova $1,$0\\0A lfence'),
        'barrier': ('~{flags}', '~{flags},~{memory}'),
        'clobber': ('~{flags}', '~{flags},~{r14}'),
        'side_effects': ('call ptr asm ', 'call ptr asm sideeffect '),
        'address_space': ('ptr', 'ptr addrspace(3)'),
        'width': ('ptr', 'i32'),
    }
    negative = fixture[:fixture.index('define ptr @clamp_ptr')]
    for name, (old, new) in controls.items():
        definition = base[base.index('define ptr @clamp_ptr'):]
        definition = definition.replace('@clamp_ptr', '@' + name)
        if name == 'width':
            definition = definition.replace('i64', 'i32')
        negative += definition.replace(old, new)
    (out / 'negative.ll').write_text(negative)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        with (out / (label + '.log')).open('w') as log:
            result = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT)
        commands.append({'label': label, 'argv': argv, 'returncode': result.returncode})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()

    def lower(label, source, target):
        run(label, ['opt-18', '-load-pass-plugin', args.plugin.resolve(),
            '-passes=ebpfos-user-pointer-clamp,verify', '-S', source, '-o', target])

    lower('lower', out / 'before.ll', out / 'after.ll')
    lowered = (out / 'after.ll').read_text()
    assert ' asm ' not in lowered
    assert lowered.count('icmp ugt i64') == 4
    assert lowered.count('select i1') == 4
    lower('repeat', out / 'after.ll', out / 'repeat.ll')
    assert 'lowered=0' in (out / 'repeat.log').read_text()
    lower('negative', out / 'negative.ll', out / 'negative-after.ll')
    assert (out / 'negative-after.ll').read_text().count(' asm ') == len(controls)
    for name in ('native', 'after'):
        run('codegen-' + name, ['llc-18', '-filetype=obj', out / (name + '.ll'),
            '-o', out / (name + '.o')])
    run('codegen-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        out / 'after.ll', '-o', out / 'after-bpf.o'])
    run('link', ['clang-18', '-O2', here / 'user_pointer_clamp_compare.c',
        out / 'native.o', out / 'after.o', '-o', out / 'compare'])
    run('compare', [out / 'compare'])
    result = {'host_comparisons': (19**2 + 65536) * 4, 'differences': 0,
              'negative_controls_retained': sorted(controls), 'idempotent': True,
              'bpf_codegen_completed': True, 'stock_admission_attempted': False,
              'kvm_execution_attempted': False, 'pointer_dereferences': 0}
    (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
