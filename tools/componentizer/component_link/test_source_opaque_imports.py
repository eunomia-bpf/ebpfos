#!/usr/bin/env python3
"""Source-only composition may compare an opaque C pointer without its layout."""
import argparse
import json
import subprocess
from pathlib import Path
from test_packet_imports import META


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ['tool', 'previous', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    header = ('target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
              'target triple = "x86_64-unknown-linux-gnu"\n')
    meta = META.replace('TYPES', '!5, !10, !5').replace(
        'file: !1, size: 64, elements: !8)', 'file: !1, flags: DIFlagFwdDecl)')
    caller = header+'''define i64 @root(ptr %p, i64 %x) {
 %address = call ptr @produce(ptr %p)
 %result = call i64 @provider(ptr %address, i64 %x)
 ret i64 %result
}
declare ptr @produce(ptr)
declare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider(ptr, i64)
'''+meta
    provider = header+'''define i64 @provider(ptr %p, i64 %x) !dbg !15 !ebpfos.source.value-abi !13 {
 %result = add i64 %x, 1
 ret i64 %result
}
'''+meta
    records = []

    def run(command, accepted=True):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        assert (result.returncode == 0) == accepted, (command, result.stdout, result.stderr)
        return result

    def check(label, source, body, accepted, *, tool=None, flags=('--source-closure',)):
        directory = args.out/label
        directory.mkdir(exist_ok=True)
        for name, text in [('caller', source), ('provider', body)]:
            (directory/(name+'.ll')).write_text(text)
            run(['llvm-as-18', directory/(name+'.ll'), '-o', directory/(name+'.bc')])
            run(['opt-18', '-passes=verify', directory/(name+'.bc'), '-disable-output'])
        result = run([(tool or args.tool).resolve(), *flags, directory/'caller.bc',
                      directory/'joined.bc', directory/'provider.bc'], accepted)
        records.append(dict(case=label, accepted=accepted,
                            message=(result.stdout+result.stderr).strip()))
        if accepted:
            run(['opt-18', '-passes=verify', directory/'joined.bc', '-disable-output'])
            text = run(['llvm-dis-18', directory/'joined.bc', '-o', '-']).stdout
            assert 'call ptr @produce(ptr %p)' in text
        return directory

    check('previous-unused', caller, provider, False, tool=args.previous)
    directory = check('unused', caller, provider, True)
    check('ordinary-import-still-refuses', caller, provider, False, flags=('--link',))
    check('compiled-import-still-refuses', caller.replace('x86_64-unknown-linux-gnu', 'bpf'),
          provider.replace('x86_64-unknown-linux-gnu', 'bpf'), False)
    check('fast-source-import', caller.replace('call i64 @provider', 'call fastcc i64 @provider')
          .replace('!13 i64 @provider', '!13 fastcc i64 @provider'), provider, True)
    for label, use in [
        ('load', ' %loaded = load i64, ptr %p\n'),
        ('store', ' store i64 %x, ptr %p\n'),
        ('ordered-test', ' %ordered = icmp ult ptr %p, null\n'),
        ('encode', ' %bits = ptrtoint ptr %p to i64\n'),
        ('forward', ' call void @escape(ptr %p)\n'),
    ]:
        changed = provider.replace(' %result = add', use+' %result = add')
        if label == 'forward':
            changed += '\ndeclare void @escape(ptr)\n'
        check('observed-'+label, caller, changed, False)
    identity = provider.replace(' %result = add i64 %x, 1',
        ' %null = icmp eq ptr %p, null\n %wide = zext i1 %null to i64\n %result = add i64 %x, %wide')
    identity_directory = check('identity-result', caller, identity, True)
    check('global-identity', caller, provider.replace(' %result = add i64 %x, 1',
          ' %same = icmp eq ptr %p, @cookie\n %wide = zext i1 %same to i64\n %result = add i64 %x, %wide')+
          '\n@cookie = global i8 0\n', True)
    check('different-source-record', caller, provider.replace('name: "payload"', 'name: "other"'), False)
    check('debug-source-type', caller.replace(' !ebpfos.source.value-abi !13', ''), provider, True)
    check('missing-source-type', caller.replace(' !dbg !14 !ebpfos.source.value-abi !13', ''), provider, False)
    check('logical-arity', caller.replace('!{!5, !10, !5}', '!{!5, !10}'), provider, False)
    check('forward-record-value', caller.replace(
        '!{!5, !10, !5}', '!{!5, !7, !5}'), provider.replace(
        '!{!5, !10, !5}', '!{!5, !7, !5}'), False)
    check('other-address-space', caller.replace('ptr %', 'ptr addrspace(1) %')
          .replace('produce(ptr)', 'produce(ptr addrspace(1))')
          .replace('declare ptr @produce', 'declare ptr addrspace(1) @produce')
          .replace('call ptr @produce', 'call ptr addrspace(1) @produce')
          .replace('provider(ptr,', 'provider(ptr addrspace(1),'),
          provider.replace('ptr %p', 'ptr addrspace(1) %p'), False)
    (directory/'oracle.c').write_text('''#include <stdint.h>
extern unsigned long root(void *,unsigned long);
static unsigned long produced;
void *produce(void *p){++produced;return p;}
int main(void){unsigned long object=0;
 for(unsigned long i=0;i<4097;++i){
  unsigned long x=i*18446744073709551557UL;
  if(root(i&1?&object:0,x)!=x+1 || produced!=i+1 || object)return 1;
 }return 0;}
''')
    run(['clang-18', directory/'joined.bc', directory/'oracle.c', '-o', directory/'host'])
    run([directory/'host'])
    (identity_directory/'oracle.c').write_text((directory/'oracle.c').read_text().replace(
        '!=x+1', '!=x+!(i&1)'))
    run(['clang-18', identity_directory/'joined.bc', identity_directory/'oracle.c',
         '-o', identity_directory/'host'])
    run([identity_directory/'host'])
    (args.out/'summary.json').write_text(json.dumps(dict(
        controls=records, host_return_producer_and_memory_pairs=8194,
        source_only=True, kernel_changes=0), indent=2))
    print(json.dumps(dict(controls=len(records), host_return_producer_and_memory_pairs=8194)))


if __name__ == '__main__':
    main()
