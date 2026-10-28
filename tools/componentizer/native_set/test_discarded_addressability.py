#!/usr/bin/env python3
"""Generic linked-section controls; no kernel execution or closure fixture."""
import argparse
import os
from pathlib import Path
import re

from tools.componentizer.native_set.test_native_set import btf_types, run


def controls(work, plugin, env):
    (work / 'addressability.s').write_text('''
.text
.globl entry
entry: ret
.section .discard.addressable,"aw"
.quad entry
.section .note.GNU-stack,"",@progbits
''')
    (work / 'addressability.lds').write_text('''
SECTIONS { . = 0x400000; .text : { *(.text) }
  /DISCARD/ : { *(.discard.addressable) } }
''')
    run('clang', '-c', work / 'addressability.s', '-o', work / 'addressability.o')
    run('ld', '-e', 'entry', work / 'addressability.o', '-o', work / 'retained-image')
    run('ld', '-e', 'entry', '-T', work / 'addressability.lds',
        work / 'addressability.o', '-o', work / 'discarded-image')
    (work / 'addressability.def').write_text('NATIVE_FUNCTION(native_bool, native_bool, 0)\n')
    env = {**env, 'EBPFOS_NATIVE_SET': str(work / 'addressability.def'),
           'EBPFOS_SOURCE_ELF': str(work / 'discarded-image')}
    prefix = '''target datalayout = "e-p:64:64"
@marker = internal global ptr @native_bool, section ".discard.addressable"
@llvm.used = appending global [1 x ptr] [ptr @marker], section "llvm.metadata"
@llvm.compiler.used = appending global [1 x ptr] [ptr @marker], section "llvm.metadata"
define i1 @native_bool(i32 %n) {
  %b = icmp ne i32 %n, 0
  ret i1 %b
}
'''
    caller = '''define i1 @caller(i32 %n) {
  %b = call i1 @native_bool(i32 %n)
  ret i1 %b
}
'''
    cases = [
        ('internal', prefix + caller, {}, 1, False),
        ('private', prefix.replace('internal global', 'private global') + caller, {}, 1, False),
        ('retained_section', prefix + caller, {'EBPFOS_SOURCE_ELF': str(work / 'retained-image')}, 0, True),
        ('relocatable_image', prefix + caller, {'EBPFOS_SOURCE_ELF': str(work / 'addressability.o')}, 0, True),
        ('missing_image', prefix + caller, {'EBPFOS_SOURCE_ELF': ''}, 0, True),
        ('unreadable_image', prefix + caller, {'EBPFOS_SOURCE_ELF': str(work / 'absent')}, 0, True),
        ('external_marker', prefix.replace('internal global', 'global') + caller, {}, 0, True),
        ('runtime_section', prefix.replace('.discard.addressable', '.data') + caller, {}, 0, True),
        ('runtime_load', prefix + 'define ptr @read() { %p = load volatile ptr, ptr @marker\n ret ptr %p }\n' + caller, {}, 0, True),
        ('runtime_store', prefix + 'define void @write(ptr %p) { store ptr %p, ptr @marker\n ret void }\n' + caller, {}, 0, True),
        ('runtime_escape', prefix + 'define ptr @escape() { ret ptr @marker }\n' + caller, {}, 0, True),
        ('alias_escape', prefix + '@alias = alias ptr, ptr @marker\n' + caller, {}, 0, True),
        ('aggregate_escape', prefix + '@other = global [1 x ptr] [ptr @marker]\n' + caller, {}, 0, True),
        ('module_assembly', prefix + 'module asm ".text"\n' + caller, {}, 1, False),
        ('module_unrelated_code', prefix + 'module asm ".text; .byte 0xc3"\n' + caller, {}, 1, False),
        ('module_reference', prefix + 'module asm ".data; .quad marker"\n' + caller, {}, 0, True),
        ('module_alias', prefix + 'module asm ".set hidden, marker; .data; .quad hidden"\n' + caller, {}, 0, True),
        ('module_weak_alias', prefix + 'module asm ".weakref hidden, marker; .data; .quad hidden"\n' + caller, {}, 0, True),
        ('module_symbol_version', prefix + 'module asm ".symver marker, hidden@VERSION; .data; .quad hidden"\n' + caller, {}, 0, True),
        ('module_temporary_symbol', prefix.replace('@marker', '@.Lmarker') + 'module asm ".data; .quad .Lmarker"\n' + caller, {}, 0, True),
        ('module_failed', prefix + 'module asm ".invalid_directive marker"\n' + caller, {}, 0, True),
        ('inline_reference', prefix + 'define void @read_asm() { call void asm sideeffect "movq marker(%rip), %rax", "~{rax},~{memory}"()\n ret void }\n' + caller, {}, 0, True),
        ('inline_alias', prefix + 'define void @read_asm() { call void asm sideeffect ".set hidden, marker; movq hidden(%rip), %rax", "~{rax},~{memory}"()\n ret void }\n' + caller, {}, 0, True),
        ('inline_failed', prefix + 'define void @read_asm() { call void asm sideeffect ".invalid_directive", "~{memory}"()\n ret void }\n' + caller, {}, 0, True),
        ('inline_unrelated', prefix + 'define void @read_asm() { call void asm sideeffect "mfence", "~{memory}"()\n ret void }\n' + caller, {}, 1, False),
        ('real_callback', prefix + '@callback = global ptr @native_bool\n' + caller, {}, 1, True),
    ]
    for name, source, settings, removed, pending in cases:
        path = work / ('addressability-' + name + '.ll')
        output = work / ('addressability-' + name + '.bc')
        path.write_text(source)
        result = run('opt', plugin, '-passes=ebpfos-native-set,verify', path,
                     '-o', output, env={**env, **settings})
        ir = run('llvm-dis', output, '-o', '-').stdout
        assert ('"native_discarded_addressability":1' in result.stdout) == bool(removed), (name, result)
        marker = '.Lmarker' if name == 'module_temporary_symbol' else 'marker'
        assert ('@' + marker + ' =' not in ir) == bool(removed), (name, ir)
        assert ('"native_deferred_initializers":1' in result.stdout) == pending, (name, result)
        assert ('section ".ksyms"' not in ir) == pending, (name, ir)
        executable = re.sub(r', !ebpfos\.native\.entry !\d+', '', ir)
        executable = re.sub(r' #\d+(?=\n)', '', executable)
        assert '  %b = call i1 @native_bool(i32 %n)\n  ret i1 %b' in executable, (name, ir)
        if name == 'real_callback':
            assert '@callback = global ptr @native_bool' in ir, ir
        # Raw source machine assembly has its separate lifting obligation;
        # these effect controls assert unchanged IR, not BPF code generation.
        if not pending and name not in {'module_unrelated_code', 'inline_unrelated'}:
            obj = work / ('addressability-' + name + '.o')
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', output, '-o', obj)
            relocations = run('llvm-readelf', '-r', obj).stdout
            assert re.search(r'R_BPF_64_32\s+[^\n]*\bnative_bool\b', relocations), relocations
            assert any(t['kind'] == 12 and t['name'] == 'native_bool' and t['count'] == 2
                       for t in btf_types(obj).values()), name
            assert '.discard.addressable' not in run('llvm-readelf', '-S', obj).stdout, name
        print('discarded_addressability_' + name + ' PASS')
    return work / 'discarded-image', work / 'addressability-internal.ll'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    # Use an actual compiler-produced FUNC prototype, independently of the
    # linked-section control image. This is a host compiler control only.
    (args.work / 'native.c').write_text('_Bool native_bool(unsigned n) { return n != 0; }\n')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', args.work / 'native.c',
        '-o', args.work / 'native.o')
    controls(args.work, '-load-pass-plugin=' + str(args.plugin.resolve()),
             {**os.environ, 'EBPFOS_TYPE_BTF': str((args.work / 'native.o').resolve())})
