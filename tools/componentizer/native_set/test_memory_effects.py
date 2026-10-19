#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Exercise native effect retention with the existing shared callback controls."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def run(command, env=None):
    result = subprocess.run(list(map(str, command)), env=env, capture_output=True, text=True)
    assert not result.returncode, result.stdout + result.stderr
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--types', type=Path, required=True)
    parser.add_argument('--bindings', type=Path, required=True)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.absolute()
    out.mkdir(parents=True, exist_ok=True)
    # Capture source calls before native import deletes either definition.
    # The provider-free image path makes this exercise the source proof only.
    no_provider=out/'source-only';no_provider.mkdir(exist_ok=True)
    image_link=no_provider/'vmlinux'
    if not image_link.exists():image_link.symlink_to(args.vmlinux.absolute())
    source_only=out/'source-calls.ll'
    source_only.write_text('''target triple = "x86_64-unknown-linux-gnu"
@cell = external global i64
declare void @opaque() memory(none)
define void @native_irq_disable() { ret void }
define void @native_irq_enable() { call void @native_irq_disable()
  ret void }
define void @native_write_cr3(i64 %value) { call void @opaque() memory(none)
  ret void }
''')
    source_list=out/'source-calls.def'
    source_list.write_text(''.join('NATIVE_FUNCTION('+name+', '+name+', KF_DESTRUCTIVE)\n'
        for name in ['native_irq_disable','native_irq_enable','native_write_cr3']))
    source_env={**os.environ,'EBPFOS_TYPE_BTF':str(image_link),
                'EBPFOS_NATIVE_SET':str(source_list)}
    previous=source_only
    for index in range(2):
        result=out/('source-calls-'+str(index)+'.bc')
        log=run(['opt-18','-load-pass-plugin='+str(args.types.absolute()),
                 '-passes=ebpfos-native-set,verify',previous,'-o',result],source_env)
        (out/('source-calls-'+str(index)+'.log')).write_text(log)
        ir=run(['llvm-dis-18',result,'-o','-'])
        declarations={name:next(line for line in ir.splitlines()if line.startswith('declare')and '@'+name+'('in line)
                      for name in ['native_irq_disable','native_irq_enable','native_write_cr3']}
        assert all('!ebpfos.native.addressable-memory-free' in declarations[name]
                   for name in ['native_irq_disable','native_irq_enable']),declarations
        assert '!ebpfos.native.addressable-memory-read-only'not in declarations['native_write_cr3'],declarations
        assert '!ebpfos.native.addressable-memory-free'not in declarations['native_write_cr3'],declarations
        assert 'closed-source-and-intrinsic-effects'in ir
        previous=result
    run(['llvm-diff-18',out/'source-calls-0.bc',out/'source-calls-1.bc'])
    source = Path(__file__).parents[1] / 'indirect_calls/fixture.c'
    (out / 'source.c').write_text(source.read_text() + '''
extern void native_irq_disable(void), native_irq_enable(void);
extern unsigned long native_read_cr4(void);
extern void native_write_cr3(unsigned long);
void imported_effect(unsigned which) {
    if (which == 1) native_irq_disable();
    else if (which == 2) native_irq_enable();
    else if (which == 3) (void)native_read_cr4();
    else if (which == 4) native_write_cr3(which);
}
''')
    native_list = out / 'native.def'
    native_list.write_text(''.join('NATIVE_INLINE_FUNCTION(' + name + ', ' + name +
                                 ', KF_DESTRUCTIVE)\n' for name in
                                 ('native_irq_disable', 'native_irq_enable', 'native_read_cr4',
                                  'native_write_cr3')))
    flags = ['-O1', '-g', '-mllvm', '-funcspec-max-iters=0']
    run(['clang-18', *flags, '-emit-llvm', '-c', out / 'source.c', '-o', out / 'source.bc'])
    run(['clang-18', '-target', 'bpf', *flags, '-c', out / 'source.c', '-o', out / 'source.o'])
    provider = args.vmlinux.absolute().parent / 'kernel/ebpfos/native_inline.o'
    assert provider.exists()
    absent = out / 'absent-provider'
    absent.mkdir(exist_ok=True)
    if not (absent / 'vmlinux').exists():
        (absent / 'vmlinux').symlink_to(args.vmlinux.absolute())
    reports = {}
    for arm, image in [('before', absent / 'vmlinux'), ('after', args.vmlinux.absolute())]:
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(image),
               'EBPFOS_NATIVE_SET': str(native_list), 'EBPFOS_NATIVE_INLINE_IR': str(provider),
               'EBPFOS_STATIC_CALL_BTF': str(out / 'source.o'),
               'EBPFOS_INDIRECT_OUT': str(out / (arm + '.json'))}
        log = run(['opt-18', '-load-pass-plugin=' + str(args.types.absolute()),
                   '-passes=ebpfos-native-set,verify', out / 'source.bc',
                   '-o', out / (arm + '.bc')], env)
        (out / (arm + '-native.log')).write_text(log)
        run(['opt-18', '-load-pass-plugin=' + str(args.bindings.absolute()),
             '-passes=ebpfos-indirect-discovery,verify', out / (arm + '.bc'),
             '-disable-output'], env)
        reports[arm] = json.loads((out / (arm + '.json')).read_text())
    run(['llvm-diff-18', out / 'before.bc', out / 'after.bc'])
    assert not reports['after']['unattributed_writes']
    assert len(reports['before']['unattributed_writes']) == 4
    before = {row['name']: row for row in reports['before']['fields']}
    after = {row['name']: row for row in reports['after']['fields']}
    closed = []
    for name, row in after.items():
        if row['closed']:
            assert not before[name]['closed'], name
            assert 'unattributed_memory_writes' in before[name]['unknown'], name
            closed.append(name)
    assert closed
    assert json.loads((out / 'after-native.log').read_text().splitlines()[-1])['native_addressable_memory_free'] == 3
    # An opaque native read still observes callback storage. Closed target
    # sets do not authorize replacing observed source function values.
    env['EBPFOS_FIELD_BINDINGS_OUT'] = str(out / 'after-lower.json')
    run(['opt-18', '-load-pass-plugin=' + str(args.bindings.absolute()),
         '-passes=ebpfos-indirect-lower,verify', out / 'after.bc',
         '-disable-output'], env)
    lowered = json.loads((out / 'after-lower.json').read_text())
    assert all(not row['encoded'] for row in lowered['fields'])
    summary = {'shared_control_fields_closed': closed, 'before_unknown_writers': 4,
               'after_unknown_writers': 0, 'native_effects': 3, 'llvm_diff_rc': 0,
               'opaque_reads_prevent_encoding': True,
               'original_functions_newly_admitted': 0, 'executed': False}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
