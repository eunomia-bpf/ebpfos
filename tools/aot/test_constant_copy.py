"""A kernel object the version reads stays the kernel's object.

`permitsConstantPoolCopy` decides which imported global may become a private
copy in the version. Kernel data must not: a `.ksyms` binding is live storage,
a linker-range object (`__stop_sched_class`) is placed by the linker, and a
`weak_odr` definition is shared by other translation units. Each was measured
to be copied before 2026-11-12, which gave the version a snapshot of a kernel
object - and for `shmem_aops`, a copy with null function pointers compared by
address.
"""
import json
import subprocess
from pathlib import Path

import pytest

from tests.toolchain import build

LOWERED = r'''
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"

@live = external constant ptr, section ".ksyms", align 8
@ranged = external constant ptr, section "__stop_ranged", align 8
@shared = external constant ptr, align 8
@text = external constant [12 x i8], section "__ranged_strings", align 1
@weak_text = external constant [1 x i8], section ".ksyms", align 1
@weak_twin = external constant [1 x i8], section ".ksyms", align 1

define i64 @entry(i64 %x) {
  call void asm sideeffect "nop # ${0:c}, ${1:c}", "i,i"(ptr @weak_text, ptr @weak_twin)
  %a = load ptr, ptr @live, align 8
  %t = load i8, ptr @text, align 1
  %b = load ptr, ptr @ranged, align 8
  %c = load ptr, ptr @shared, align 8
  %n = icmp eq ptr %a, %b
  %m = icmp eq ptr %b, %c
  %both = and i1 %n, %m
  %tv = zext i8 %t to i64
  %value = add i64 %tv, 0
  %valueb = zext i1 %both to i64
  %sum = add i64 %value, %valueb
  %out = add i64 %sum, %x
  ret i64 %out
}
'''

# The provider is the x86_64 source unit: it defines the same names, as the
# source compile leaves them.
SOURCE = r'''
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "x86_64-unknown-linux-gnu"

@live = weak_odr dso_local local_unnamed_addr constant ptr null, section ".ksyms", align 8
@text = weak_odr dso_local local_unnamed_addr constant [12 x i8] c"literal text", section "__ranged_strings", align 1
@ranged = weak_odr dso_local local_unnamed_addr constant ptr null, section "__stop_ranged", align 8
@shared = weak_odr dso_local local_unnamed_addr constant ptr null, align 8
@plain = weak_odr dso_local local_unnamed_addr constant ptr null, align 8
@weak_text = weak_odr dso_local unnamed_addr constant [12 x i8] c"literal text", align 1
@weak_twin = weak_odr dso_local unnamed_addr constant [12 x i8] c"literal text", align 1
'''


def test_kernel_data_keeps_its_binding_through_the_import(tmp_path):
    lowered, source = tmp_path/'lowered.ll', tmp_path/'source.ll'
    lowered.write_text(LOWERED)
    source.write_text(SOURCE)
    compiled, out = tmp_path/'compiled.bc', tmp_path/'out.bc'
    subprocess.run(['llvm-as-18', str(lowered), '-o', str(compiled)], check=True)
    provider = tmp_path/'source.bc'
    subprocess.run(['llvm-as-18', str(source), '-o', str(provider)], check=True)
    names = tmp_path/'names.txt'
    names.write_text('entry\n')
    providers = tmp_path/'providers.json'
    providers.write_text(json.dumps({'live': str(provider), 'ranged': str(provider),
                                     'shared': str(provider), 'plain': str(provider),
                                     'weak_text': str(provider), 'weak_twin': str(provider)}))
    subprocess.run([build('aot/census_unit.cpp'), '--imports', str(providers), str(names),
                    '--source-objects', str(provider), str(names),
                    str(compiled), 'entry', str(out)], check=True)
    text = subprocess.check_output(['llvm-dis-18', str(out), '-o', '-'], text=True)
    # A kernel object is a reference, never a private definition. What
    # matters is no initializer on any of them: a definition would bind the
    # version to a snapshot of the object instead of the running kernel's.
    def declaration(name):
        rows = [row for row in text.splitlines() if row.startswith('@%s = ' % name)]
        assert len(rows) == 1, (name, rows, text)
        return rows[0]

    for name in ('live', 'ranged', 'shared'):
        row = declaration(name)
        assert row.startswith('@%s = external' % name), row
        assert ' ptr null' not in row, row
    assert '.ksyms' in declaration('live'), declaration('live')
    # The binding wins the section: a kernel object is reached through .ksyms
    # whatever section the version's own declaration named.
    assert '.ksyms' in declaration('ranged'), declaration('ranged')
    # The other half of the rule: a byte array in a linker range is a literal
    # the version carries, with its own bytes.
    literal = declaration('text')
    assert 'c"literal text"' in literal, literal
    for name in ('weak_text','weak_twin'):
        row = declaration(name)
        assert 'constant [12 x i8] c"literal text"' in row, row
        assert '.ksyms' not in row, row
    assert all('= internal' not in declaration(name) or 'constant' in declaration(name)
               for name in ('live', 'ranged', 'shared')), text
    # Two independently packaged providers release their private contexts.
    # Their functions, types and metadata must belong to the consuming
    # module's context before the importer inspects or links either result.
    root=tmp_path/'root.ll'
    root.write_text('target triple = "bpf"\n'
                    'declare i64 @helper_a(i64)\n'
                    'define i64 @entry(i64 %x) {\n'
                    ' %r=call i64 @helper_a(i64 %x)\n ret i64 %r\n}\n')
    units=tmp_path/'units'
    for name,body in [('helper_a','declare i64 @helper_b(i64)\n'
                       'define i64 @helper_a(i64 %x) {\n'
                       ' %r=call i64 @helper_b(i64 %x)\n ret i64 %r\n}\n'),
                      ('helper_b','define i64 @helper_b(i64 %x) {\n'
                       ' %r=add i64 %x, 19\n ret i64 %r\n}\n')]:
        folder=units/name;folder.mkdir(parents=True)
        original=folder/'lowered.ll';original.write_text('target triple = "bpf"\n'+body)
        subprocess.run(['llvm-as-18',original,'-o',folder/'lowered.bc'],check=True)
    providers.write_text(json.dumps(dict(source_root=str(units),
                         units={name:[name,''] for name in ('helper_a','helper_b')})))
    subprocess.run([build('aot/census_unit.cpp'),'--imports',providers,names,
                    root,'entry',out],check=True)
    subprocess.run(['opt-18','-passes=verify','-disable-output',out],check=True)
    definitions=subprocess.check_output(['llvm-nm-18','--defined-only',out],text=True)
    assert all(name in definitions for name in ('entry','helper_a','helper_b')),definitions
    # A typed native declaration is already resolved. An offered source
    # initializer must not replace its pointer value type with const-void.
    typed=tmp_path/'typed.ll'
    typed.write_text(LOWERED.replace('@live = external constant ptr, section ".ksyms", align 8',
        '@live = external constant ptr, section ".ksyms", align 8, !dbg !0')+'''
!llvm.dbg.cu = !{!2}
!llvm.module.flags = !{!7}
!0 = !DIGlobalVariableExpression(var: !1, expr: !DIExpression())
!1 = distinct !DIGlobalVariable(name: "live", linkageName: "live", scope: !2, file: !3, type: !4, isLocal: false, isDefinition: false)
!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "typed native binding", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !5)
!3 = !DIFile(filename: "typed.c", directory: "/")
!4 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !6, size: 64)
!5 = !{!0}
!6 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!7 = !{i32 2, !"Debug Info Version", i32 3}
''')
    source.write_text(SOURCE.replace('section ".ksyms", ',''))
    subprocess.run(['llvm-as-18',source,'-o',provider],check=True)
    providers.write_text(json.dumps({name:str(provider) for name in ('live','ranged','shared','plain','text')}))
    subprocess.run([build('aot/census_unit.cpp'),'--imports',providers,names,
                    '--source-objects',provider,names,typed,'entry',out],check=True)
    typed_text=subprocess.check_output(['llvm-dis-18',out,'-o','-'],text=True)
    import re
    metadata=dict(re.findall(r'^!(\d+) = (.+)$',typed_text,re.M))
    declaration=next(line for line in typed_text.splitlines() if line.startswith('@live = '))
    expression=metadata[re.search(r'!dbg !(\d+)',declaration)[1]]
    variable=metadata[re.search(r'var: !(\d+)',expression)[1]]
    value_type=metadata[re.search(r'type: !(\d+)',variable)[1]]
    assert 'DW_TAG_pointer_type' in value_type,(declaration,variable,value_type)
