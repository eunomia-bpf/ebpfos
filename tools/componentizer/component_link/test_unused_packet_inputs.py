#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Unused pointer registers at independently selected packet joins."""
import argparse
import json
import subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_layout_imports import sources
from tools.componentizer.component_link.test_packet_imports import META


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['linker', 'previous-linker', 'out']:
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    controls = []
    host_pairs = 0

    def run(args):
        r = subprocess.run(list(map(str, args)), capture_output=True, text=True)
        assert r.returncode == 0, (args, r.stdout, r.stderr)
        return r.stdout

    def erased(old, new, width):
        caller, body, _ = sources(4, old, new, width)
        body = body.replace('ptr %a1', 'i64 %a1').replace(
            ' %bits1 = ptrtoint i64 %a1 to i64\n', '').replace('%bits1', '0')
        types = ['!10' if i == 0 else '!2002' if i == 1 else '!6' if width == 32 else '!5' for i in new]
        types.append('!1003')
        body = body.replace('type: !11, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition',
                            'type: !2000, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition')
        body += '\n!2000 = !DISubroutineType(types: !2001)\n!2001 = !{!5, ' + ', '.join(types) + '}\n'
        body += '!2002 = !DIBasicType(name: "__ebpfos_unused_argument", size: 64, encoding: DW_ATE_unsigned)\n'
        return caller, body

    def link(label, caller, body, accept, tool=None, restored=False):
        d = a.out / label
        d.mkdir(exist_ok=True)
        for name, text in [('caller', caller), ('provider', body)]:
            (d / (name + '.ll')).write_text(text)
            run(['llvm-as-18', d / (name + '.ll'), '-o', d / (name + '.bc')])
        target = 'zz_provider' if '@zz_provider' in body else 'provider'
        (d / 'members').write_text('root\n' + target + '\n')
        (d / 'units.tsv').write_text('function\tunit\nroot\t' + str(d / 'caller.bc') + '\n' + target + '\t' + str(d / 'provider.bc') + '\n')
        args = [str((tool or a.linker).resolve()), '--compiled-units', '--units', str(d / 'units.tsv'),
                '--members', str(d / 'members'), '--entry', 'root', '--out', str(d / 'linked.bc'),
                '--graph', str(d / 'graph.tsv')]
        r = subprocess.run(args, capture_output=True, text=True)
        (d / 'link.log').write_text(r.stdout + r.stderr)
        assert (r.returncode == 0) == accept, (label, r.stdout, r.stderr)
        controls.append(dict(case=label, accepted=accept, diagnostic=r.stdout + r.stderr))
        if accept:
            run(['opt-18', '-passes=verify', d / 'linked.bc', '-disable-output'])
            if not restored:
                run(['llvm-diff-18', d / 'provider.bc', d / 'linked.bc', target])
            text = run(['llvm-dis-18', d / 'linked.bc', '-o', '-'])
            root = text.split('define i64 @root(', 1)[1].split('\n}', 1)[0]
            assert 'inttoptr' not in root
            line = next(x for x in root.splitlines() if 'call i64 @' + target + '(' in x)
            if restored:
                assert 'ptr %a' in line and 'ptr %b' in line, line
                assert 'define i64 @provider(ptr ' in text
            else:
                assert 'i64 0' in line, line
        return d

    for width in [32, 64]:
        for index, old in enumerate([None, [1], [0, 2], [0]]):
            for new in [[0, 1], [0, 2, 1]]:
                caller, body = erased(old, new, width)
                label = str(width) + '-' + str(index) + '-' + str(len(new))
                link(label + '-before', caller, body, False, a.previous_linker)
                d = link(label, caller, body, True)
                ctype = 'unsigned int' if width == 32 else 'unsigned long'
                oracle = '''extern unsigned long root(unsigned long *,unsigned long *,CTYPE,CTYPE);
static unsigned calls;unsigned long produce(unsigned long x){++calls;return x;}
int main(void){for(unsigned long i=0;i<1024;++i){unsigned long old=i*37,a=old,b=i*59;
unsigned long raw=i*18446744073709551557UL;calls=0;
unsigned long got=root(&a,&b,(CTYPE)(raw+2),(CTYPE)(raw+3));
if(got!=old+(unsigned long)&a+(CTYPE)(raw+2)+(CTYPE)(raw+3)||a!=old+1||b!=i*59||calls!=1)return 1;}return 0;}
'''.replace('CTYPE', ctype)
                (d / 'oracle.c').write_text(oracle)
                run(['clang-18', '-O2', '-Wno-override-module', d / 'linked.bc', d / 'oracle.c', '-o', d / 'native'])
                run([d / 'native'])
                host_pairs += 1024
    caller, body = erased(None, [0, 1], 64)
    for label, left, right in [
        ('observed-integer', caller, body.replace(' ret i64 %sum3', ' %observed = add i64 %sum3, %a1\n ret i64 %observed')),
        ('compared', caller, body.replace(' ret i64 %sum3', ' %observed = icmp eq i64 %a1, 0\n %flag = zext i1 %observed to i64\n ret i64 %flag')),
        ('forwarded', caller, body.replace(' ret i64 %sum3', ' call void @observe(i64 %a1)\n ret i64 %sum3') + '\ndeclare void @observe(i64)\n'),
        ('missing-erasure-witness', caller, body.replace('__ebpfos_unused_argument', 'long unsigned int')),
        ('wrong-erasure-width', caller, body.replace('name: "__ebpfos_unused_argument", size: 64', 'name: "__ebpfos_unused_argument", size: 32')),
        ('wrong-erasure-encoding', caller, body.replace('name: "__ebpfos_unused_argument", size: 64, encoding: DW_ATE_unsigned', 'name: "__ebpfos_unused_argument", size: 64, encoding: DW_ATE_signed')),
        ('source-conflict', caller, body.replace('name: "value"', 'name: "different"')),
        ('source-missing', caller.replace(' !ebpfos.source.value-abi !13', ''), body),
        ('native-provider', caller, body.replace(') #1 !dbg', ') #1 section ".ksyms" !dbg')),
        ('host-boundary', caller.replace('target triple = "bpf"', 'target triple = "x86_64"'), body.replace('target triple = "bpf"', 'target triple = "x86_64"')),
        ('address-escape', caller + '\n@escaped = global ptr @provider\n', body),
        ('musttail', caller.replace(' %result = call', ' %result = musttail call'), body),
        ('special-register', caller, body.replace('i64 %a1', 'i64 inreg %a1', 1)),
    ]:
        link(label, left, right, False)
    # Actual producers of unused pointer arguments still execute. No pointer
    # value reaches the scalar register, even when the old slot was a packet.
    caller, body = erased([0, 2], [0, 1], 64)
    caller = caller.replace(' %word1 = ptrtoint ptr %a1',
                            ' %made = call ptr @make(ptr %a1)\n %word1 = ptrtoint ptr %made') + '\ndeclare ptr @make(ptr)\n'
    d = link('effectful-unused-producer', caller, body, True)
    text = run(['llvm-dis-18', d / 'linked.bc', '-o', '-'])
    assert 'call ptr @make(' in text
    oracle = """extern unsigned long root(unsigned long *,unsigned long *,unsigned long,unsigned long);
static unsigned calls,makes;unsigned long produce(unsigned long x){++calls;return x;}
void *make(void *p){++makes;return p;}
int main(void){for(unsigned long i=0;i<1024;++i){unsigned long old=i*37,a=old,b=i*59;
unsigned long raw=i*18446744073709551557UL;calls=makes=0;
unsigned long got=root(&a,i%2?&b:0,raw+2,raw+3);
if(got!=old+(unsigned long)&a+(raw+2)+(raw+3)||a!=old+1||b!=i*59||calls!=1||makes!=1)return 1;}return 0;}
"""
    (d / 'oracle.c').write_text(oracle)
    run(['clang-18', '-O2', '-Wno-override-module', d / 'linked.bc', d / 'oracle.c', '-o', d / 'native'])
    run([d / 'native'])
    host_pairs += 1024
    # Caller packet privacy and still-observed pointer provenance stay exact.
    for label, left in [
        ('packet-capture', caller.replace(' %result = call', ' call void @escape(ptr %packet)\n %result = call') + '\ndeclare void @escape(ptr)\n'),
        ('still-observed-pointer-bits', caller.replace('ptr %a0, i64 %produced', 'i64 17, i64 %produced').replace('i64 @provider(ptr, i64', 'i64 @provider(i64, i64')),
    ]:
        link(label, left, body, False)
    # A callback's unused pointer inputs need no opaque pointee layout.
    # Its actual source signature remains intact, including node identity.
    header = 'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
    meta = META.replace('TYPES', '!5, !10, !10, !5')
    meta = meta.replace('!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "payload", file: !1, size: 64, elements: !8)',
                        '!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "payload", file: !1, flags: DIFlagFwdDecl)')
    caller = header + """@callback = global ptr @provider
define i64 @root(ptr %a, ptr %b, i64 %c) {
 %result = call i64 @provider(ptr %a, ptr %b, i64 %c)
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider(ptr, ptr, i64)
""" + meta
    body = header + """define i64 @provider(i64 %a, i64 %b, i64 %c) !dbg !15 !ebpfos.source.value-abi !13 {
 ret i64 17
}
""" + meta.replace('type: !11, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition',
                    'type: !2000, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition') + """
!2000 = !DISubroutineType(types: !2001)
!2001 = !{!5, !2002, !2002, !5}
!2002 = !DIBasicType(name: "__ebpfos_unused_argument", size: 64, encoding: DW_ATE_unsigned)
"""
    link('opaque-callback-before', caller, body, False, a.previous_linker)
    d = link('opaque-callback', caller, body, True, restored=True)
    oracle = """extern unsigned long root(void *,void *,unsigned long);
extern unsigned long provider(void *,void *,unsigned long);
unsigned long (*callback)(void *,void *,unsigned long)=provider;
int main(void){for(unsigned long i=0;i<1024;++i){unsigned long x=i;
if(root(i%2?&x:0,i%3?&x:0,i)!=17||callback(&x,0,i)!=17||x!=i)return 1;}return 0;}
"""
    (d / 'oracle.c').write_text(oracle)
    run(['clang-18', '-O2', '-Wno-override-module', d / 'linked.bc', d / 'oracle.c', '-o', d / 'native'])
    run([d / 'native'])
    host_pairs += 2048
    narrow_caller = caller.replace('i64 %c', 'i16 %c').replace('i64 @provider(ptr, ptr, i64)',
                                   'i64 @provider(ptr, ptr, i16 zeroext)').replace('ptr %b, i16 %c)', 'ptr %b, i16 zeroext %c)')
    narrow_body = body.replace('i64 %c', 'i16 %c')
    def narrow_types(text):
        return text.replace('!12 = !{!5, !10, !10, !5}', '!12 = !{!5, !10, !10, !2010}').replace(
            '!2001 = !{!5, !2002, !2002, !5}', '!2001 = !{!5, !2002, !2002, !2010}') + '\n!2010 = !DIBasicType(name: "unsigned short", size: 16, encoding: DW_ATE_unsigned)\n'
    narrow_caller, narrow_body = map(narrow_types, [narrow_caller, narrow_body])
    link('opaque-narrow-before', narrow_caller, narrow_body, False, a.previous_linker)
    link('opaque-narrow-input', narrow_caller, narrow_body, True, restored=True)
    for label, left, right in [
        ('opaque-observed-scalar', caller, body.replace(' ret i64 17', ' ret i64 %c')),
        ('opaque-observed-erasure', caller, body.replace(' ret i64 17', ' ret i64 %a')),
        ('opaque-wrong-marker', caller, body.replace('__ebpfos_unused_argument', 'unsigned long')),
        ('opaque-distinct-declaration', caller, body.replace('file: !1, flags: DIFlagFwdDecl', 'file: !1, line: 9, flags: DIFlagFwdDecl')),
        ('opaque-missing-source', caller.replace(' !ebpfos.source.value-abi !13', '').replace('!dbg !14 ', ''), body),
        ('opaque-source-conflict', caller, body.replace('name: "payload"', 'name: "other"')),
        ('opaque-native', caller, body.replace(') !dbg !15', ') section ".ksyms" !dbg !15')),
    ]:
        link(label, left, right, False)
    result = dict(controls=len(controls), host_pairs=host_pairs, failures=0, kvm=False, cases=controls)
    (a.out / 'summary.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k != 'cases'}))
