#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Equal pointer register lists still need the private-packet join proof."""
import argparse
import json
import os
import subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META
from tools.componentizer.component_link.test_packet_layout_imports import sources as layout_sources


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'previous', 'audit', 'btf', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--native-plugin', type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    header = ('target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
              'target triple = "bpf"\n')
    meta = META.replace('TYPES', '!5, !10, !10, !10, !10')
    caller = header + '''define i64 @root(ptr %a, ptr %b, ptr %c, ptr %d) {
 %packet = alloca [1 x i64], align 8
 %word = ptrtoint ptr %a to i64
 %slot = getelementptr inbounds [1 x i64], ptr %packet, i32 0, i32 0
 store i64 %word, ptr %slot, align 8
 %result = call i64 @provider(ptr %b, ptr %c, ptr %d, ptr nocapture readonly %packet) #0
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider(ptr, ptr, ptr, ptr nocapture readonly) #0
attributes #0 = { "ebpfos.scalar-tail"="r1,2,3;0:i64;" }
''' + meta
    provider = header + '''define i64 @provider(ptr %a, ptr %b, ptr %c, ptr %d) !dbg !15 !ebpfos.source.value-abi !13 {
 %x = load i64, ptr %a
 %y = load i64, ptr %b
 %z = load i64, ptr %c
 %w = load i64, ptr %d
 %aa = add i64 %x, 100
 %bb = add i64 %y, 200
 %cc = add i64 %z, 300
 %dd = add i64 %w, 400
 store i64 %aa, ptr %a
 store i64 %bb, ptr %b
 store i64 %cc, ptr %c
 store i64 %dd, ptr %d
 ret i64 %x
}
''' + meta
    records = []

    def run(cmd, accepted=True):
        r = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
        assert (r.returncode == 0) == accepted, (cmd, r.stdout, r.stderr)
        return r

    def check(label, source, body, accepted, tool=None, replace_native=False, extra=None):
        d = a.out / label
        d.mkdir(exist_ok=True)
        for name, text in [('caller', source), ('provider', body)]:
            (d / (name + '.ll')).write_text(text)
            run(['llvm-as-18', d / (name + '.ll'), '-o', d / (name + '.bc')])
        paths = [d / 'provider.bc']
        if extra is not None:
            (d / 'extra.ll').write_text(extra)
            run(['llvm-as-18', d / 'extra.ll', '-o', d / 'extra.bc'])
            paths.append(d / 'extra.bc')
        r = run([(tool or a.tool).resolve(), *(['--replace-native'] if replace_native else []),
                 d / 'caller.bc', d / 'joined.bc', *paths], accepted)
        records.append(dict(case=label, accepted=accepted, message=(r.stdout + r.stderr).strip()))
        if accepted:
            run(['llvm-link-18', d / 'joined.bc', d / 'provider.bc', '-o', d / 'linked.bc'])
            run(['opt-18', '-passes=verify', d / 'linked.bc', '-disable-output'])
        return d

    old = check('previous-equal-pointer-list', caller, provider, False, a.previous)
    run(['llvm-link-18', old / 'caller.bc', old / 'provider.bc', '-o', old / 'linked.bc'])
    new = check('restored', caller, provider, True)
    text = run(['llvm-dis-18', new / 'joined.bc', '-o', '-']).stdout
    assert 'restored_packet_import' in records[-1]['message']
    assert 'call i64 @provider(ptr %a, ptr %b, ptr %c, ptr %d)' in text
    assert 'inttoptr' not in text and 'ebpfos.scalar-tail' not in text
    # Bare LLVM linking silently coalesces a different all-pointer argument order.
    # Exercise all four destinations, rather than only the returned word.
    oracle = '''extern unsigned long root(unsigned long *, unsigned long *, unsigned long *, unsigned long *);
int main(void) { for (unsigned long i=0;i<257;++i) {
 unsigned long a=i, b=i+1, c=i+2, d=i+3;
 if(root(&a,&b,&c,&d)!=i || a!=i+100 || b!=i+201 || c!=i+302 || d!=i+403) return 1;
} return 0; }
'''
    for d, accepted in [(old, False), (new, True)]:
        (d / 'oracle.c').write_text(oracle)
        run(['clang-18', '-Wno-override-module', d / 'linked.bc', d / 'oracle.c', '-o', d / 'native'])
        run([d / 'native'], accepted)
        audit = run([a.audit.resolve(), d / 'linked.bc', a.btf.resolve()], accepted)
        failures = json.loads(audit.stdout)['dependency_failures']
        assert failures == ([] if accepted else [dict(function='root', callee='provider',
                                                       reason='compiled_call_abi', status='packet_transport')])
    # Independent BPF compilation exports C registers even when LLVM selected
    # fastcc for the source's private call. Restore source positions first.
    fast = caller.replace('call i64 @provider', 'call fastcc i64 @provider').replace(
        '!13 i64 @provider', '!13 fastcc i64 @provider')
    check('previous-fast-packet', fast, provider, False, a.previous)
    direct = check('fast-packet-to-c', fast, provider, True)
    text = run(['llvm-dis-18', direct / 'joined.bc', '-o', '-']).stdout
    assert 'call i64 @provider(ptr %a, ptr %b, ptr %c, ptr %d)' in text
    assert 'fastcc' not in text and 'inttoptr' not in text
    (direct / 'oracle.c').write_text(oracle)
    run(['clang-18', '-Wno-override-module', direct / 'linked.bc', direct / 'oracle.c', '-o', direct / 'native'])
    run([direct / 'native'])
    run(['llc-18', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', direct / 'linked.bc', '-o', direct / 'program.o'])
    host_pairs = 514
    # The same proof also handles ordinary->packet and packet->packet layouts.
    for label, before, after in [('ordinary', None, [0, 2]),
                                  ('packet', [1], [0, 2]),
                                  ('other-packet', [0, 2], [1])]:
        source, body, chosen = layout_sources(3, before, after, 64)
        source = source.replace('call i64 @provider', 'call fastcc i64 @provider').replace(
            '!13 i64 @provider', '!13 fastcc i64 @provider')
        d = check('fast-' + label + '-to-c-packet', source, body, True)
        text = run(['llvm-dis-18', d / 'joined.bc', '-o', '-']).stdout
        assert 'fastcc' not in text and 'inttoptr' not in text
        run(['llvm-diff-18', d / 'provider.bc', d / 'linked.bc', 'provider'])
        harness = '''extern unsigned long root(unsigned long *, unsigned long *, unsigned long);
unsigned long produce(unsigned long x) { return x; }
int main(void) { for(unsigned long i=0;i<257;++i) {
 unsigned long a=i*37, b=i*59, x=i*18446744073709551557UL;
 unsigned long old=CHOSEN;
 if(root(&a,&b,x)!=old+(unsigned long)&a+(unsigned long)&b+x ||
    a!=i*37+FIRST || b!=i*59+SECOND) return 1;
} return 0; }
'''.replace('CHOSEN', 'a' if chosen == 0 else 'b').replace(
            'FIRST', str(int(chosen == 0))).replace('SECOND', str(int(chosen == 1)))
        (d / 'oracle.c').write_text(harness)
        run(['clang-18', '-O2', '-Wno-override-module', d / 'linked.bc', d / 'oracle.c', '-o', d / 'native'])
        run([d / 'native'])
        host_pairs += 257
    for label, source, body in [
        ('fast-native-boundary', fast.replace(') #0\nattributes', ') #0 section ".ksyms"\nattributes'), provider),
        ('fast-host-boundary', fast.replace('target triple = "bpf"', 'target triple = "x86_64"'),
         provider.replace('target triple = "bpf"', 'target triple = "x86_64"')),
        ('fast-source-convention', fast.replace('!DISubroutineType(types:', '!DISubroutineType(cc: DW_CC_nocall, types:'),
         provider.replace('!DISubroutineType(types:', '!DISubroutineType(cc: DW_CC_nocall, types:')),
        ('reverse-convention', caller, provider.replace('define i64 @provider', 'define fastcc i64 @provider')),
        ('fast-unknown-address', fast.replace('store i64 %word', 'store i64 17'), provider),
        ('fast-site-convention', caller.replace('!13 i64 @provider', '!13 fastcc i64 @provider'), provider),
    ]:
        check(label, source, body, False, replace_native=True)
    for label, source, body in [
        ('missing-store', caller.replace(' store i64 %word, ptr %slot, align 8\n', ''), provider),
        ('scalar-address', caller.replace('store i64 %word', 'store i64 17'), provider),
        ('volatile-store', caller.replace('store i64 %word', 'store volatile i64 %word'), provider),
        ('captured-packet', caller.replace(' %result = call', ' call void @escape(ptr %packet)\n %result = call') + '\ndeclare void @escape(ptr)\n', provider),
        ('source-mismatch', caller, provider.replace('name: "value"', 'name: "different"')),
        ('missing-source', caller.replace(' !ebpfos.source.value-abi !13', ''), provider),
        ('site-descriptor', caller.replace(') #0\n ret', ') #1\n ret') + '\nattributes #1 = { "ebpfos.scalar-tail"="r0,1,2;3:i64;" }\n', provider),
    ]:
        check(label, source, body, False)
    native = caller.replace(') #0\nattributes', ') #0 section ".ksyms"\nattributes')
    check('native-provider', native, provider, True, replace_native=True)
    check('native-provider-bad-packet', native.replace('store i64 %word', 'store i64 17'),
          provider, False, replace_native=True)
    loader = '\ndefine i32 @__wk_load_component(ptr %ctx) { ret i32 0 }\n'
    check('unused-duplicate-loader', caller, provider + loader, True,
          extra=header + loader)
    check('needed-duplicate-provider', caller, provider, False, extra=provider)
    run(['llc-18', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', new / 'linked.bc', '-o', new / 'program.o'])
    run([a.tool.resolve(), new / 'joined.bc', new / 'twice.bc', new / 'provider.bc'])
    if a.native_plugin:
        run(['llc-18', '-mtriple=bpf', '-filetype=obj', new / 'provider.bc', '-o', new / 'native-types.o'])
        (new / 'native.def').write_text('NATIVE_FUNCTION(provider, provider, 0)\n')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str((new / 'native-types.o').resolve()),
                   EBPFOS_NATIVE_SET=str((new / 'native.def').resolve()))
        for mode, accepted in [('ebpfos-native-set', False), ('ebpfos-native-preparation', True)]:
            cmd = ['opt-18', '-load-pass-plugin=' + str(a.native_plugin.resolve()),
                   '-passes=' + mode + ',verify', new / 'caller.bc', '-o', new / (mode + '.bc')]
            result = subprocess.run(list(map(str, cmd)), env=env, capture_output=True, text=True)
            (new / (mode + '.log')).write_text(result.stdout + result.stderr)
            assert (result.returncode == 0) == accepted, (mode, result.stderr)
            if not accepted:
                assert 'unresolved compiler packet ABI' in result.stderr
            else:
                text = run(['llvm-dis-18', new / (mode + '.bc'), '-o', '-']).stdout
                assert '"ebpfos.scalar-tail"="r1,2,3;0:i64;"' in text
                assert 'section ".ksyms"' not in text
            records.append(dict(case=mode, accepted=accepted, message=(result.stdout + result.stderr).strip()))
    (a.out / 'summary.json').write_text(json.dumps(dict(controls=records, host_return_and_memory_pairs=host_pairs,
                                                     unchecked_join_semantics_failed=True, stock_BPF_codegen=True)))
    print(json.dumps(dict(controls=len(records), host_return_and_memory_pairs=host_pairs)))
