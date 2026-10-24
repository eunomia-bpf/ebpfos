#!/usr/bin/env python3
"""Check address words versus dereferenceable pointers using actual image BTF."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess


SOURCE = '''
declare i32 @ebpfos_native_put_user_4(i32, ptr) section ".ksyms"
declare void @bpf_task_release(ptr) section ".ksyms"
define i32 @address_unknown(ptr %p) {
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %p)
  ret i32 %r
}
define i32 @address_null() {
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr null)
  ret i32 %r
}
define i32 @address_join(ptr %p, i1 %choose) {
  %value = select i1 %choose, ptr %p, ptr null
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %value)
  ret i32 %r
}
define void @kernel_pointer(ptr %p) {
  call void @bpf_task_release(ptr %p)
  ret void
}
define i64 @address_then_load(ptr %p) {
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %p)
  %v = load volatile i64, ptr %p
  ret i64 %v
}
define void @address_then_kernel(ptr %p) {
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %p)
  call void @bpf_task_release(ptr %p)
  ret void
}
define void @kernel_guarded(ptr %p) {
  %null = icmp eq ptr %p, null
  br i1 %null, label %done, label %use
use:
  call void @bpf_task_release(ptr %p)
  br label %done
done:
  ret void
}
define i32 @address_offset(ptr %p, i64 %index) {
  %value = getelementptr i32, ptr %p, i64 %index
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %value)
  ret i32 %r
}
define i32 @address_offset_null(i64 %index) {
  %value = getelementptr i32, ptr null, i64 %index
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %value)
  ret i32 %r
}
define i32 @address_offset_join(ptr %p, i1 %choose, i64 %index) {
  %base = select i1 %choose, ptr %p, ptr null
  %value = getelementptr i32, ptr %base, i64 %index
  %r = call i32 @ebpfos_native_put_user_4(i32 7, ptr %value)
  ret i32 %r
}
define i64 @kernel_offset_load(ptr %p, i64 %index) {
  %value = getelementptr i64, ptr %p, i64 %index
  %r = load volatile i64, ptr %value
  ret i64 %r
}
define void @kernel_offset_call(ptr %p, i64 %index) {
  %value = getelementptr i64, ptr %p, i64 %index
  call void @bpf_task_release(ptr %value)
  ret void
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for key in ('plugin', 'before-plugin', 'image', 'input', 'out'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.image.resolve()))
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, env=env, capture_output=True, text=True)
        (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
        commands.append(dict(argv=argv, rc=result.returncode))
        (args.out/'commands.json').write_text(json.dumps(commands))
        result.check_returncode()
        return result.stdout

    (args.out/'roles.ll').write_text(SOURCE)
    # The original module supplies checked terminal-instruction bindings.
    # It supplies no proof about these independent fixture arguments.
    run('link', ['llvm-link-18', args.input, args.out/'roles.ll',
                 '-o', args.out/'input.bc'])
    tables = {}
    for variant, plugin in [('before', args.before_plugin), ('after', args.plugin)]:
        command = ['opt-18', '-load-pass-plugin='+str(plugin.resolve()),
                   '-passes=ebpfos-checked-null-uses,verify']
        result = json.loads(run(variant, [*command, args.out/'input.bc',
                                         '-o', args.out/(variant+'.bc')]))
        tables[variant] = {row['function']: row for row in result['functions']}
        ir = run(variant+'-ir', ['llvm-dis-18', args.out/(variant+'.bc'), '-o', '-'])
        if variant == 'after':
            for name in ('address_then_load', 'address_then_kernel'):
                body = re.search(r'define [^\n]*@'+name+r'\([^\n]*\).*?^}', ir,
                                 re.M | re.S).group()
                assert body.index('@ebpfos_native_put_user_4') < body.index('icmp eq ptr'), body
            for name, operand in [('address_unknown', '%p'), ('address_null', 'null'),
                                  ('address_join', '%value')]:
                body = re.search(r'define [^\n]*@'+name+r'\([^\n]*\).*?^}', ir,
                                 re.M | re.S).group()
                assert 'call i32 @ebpfos_native_put_user_4(i32 7, ptr '+operand+')' in body
            repeated = json.loads(run('repeat', [*command, args.out/'after.bc',
                                                 '-o', args.out/'repeat.bc']))
            assert repeated['checked_null_uses'] == 0, repeated
            run('idempotence', ['llvm-diff-18', args.out/'after.bc', args.out/'repeat.bc'])
    expected = {
        'address_unknown': ((1, 0), (0, 0)),
        'address_null': ((0, 1), (0, 0)),
        'address_join': ((0, 1), (0, 0)),
        'kernel_pointer': ((1, 0), (1, 0)),
        'address_then_load': ((1, 0), (1, 0)),
        'address_then_kernel': ((1, 0), (1, 0)),
        'kernel_guarded': ((0, 0), (0, 0)),
        'address_offset': ((1, 0), (0, 0)),
        'address_offset_null': ((1, 0), (0, 0)),
        'address_offset_join': ((1, 0), (0, 0)),
        'kernel_offset_load': ((1, 0), (1, 0)),
        'kernel_offset_call': ((1, 0), (1, 0)),
    }
    rows = []
    for name, values in expected.items():
        for variant, (checks, conflicts) in zip(('before', 'after'), values):
            row = tables[variant][name]
            assert (row['inserted_checks'], row['null_contract_conflicts']) == (checks, conflicts), row
            rows.append(dict(function=name, variant=variant, checks=checks, conflicts=conflicts))
    (args.out/'summary.json').write_text(json.dumps(rows, indent=2)+'\n')
    print('12 native argument-role controls passed; guards remain at actual pointer uses')


if __name__ == '__main__':
    main()
