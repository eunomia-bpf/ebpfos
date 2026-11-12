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

define i64 @entry(i64 %x) {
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
                                     'shared': str(provider), 'plain': str(provider)}))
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
