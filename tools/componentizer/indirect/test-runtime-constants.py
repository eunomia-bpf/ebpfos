#!/usr/bin/env python3
"""Native text-patch differential for MC runtime-const lowering (host only)."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SHIFT = r'shrl $$12,${0:k}\0A1:\0A.pushsection runtime_shift_shift_global,\22a\22\0A.long 1b - 1 - .\0A.popsection'
POINTER = r'mov $1,$0\0A1:\0A.pushsection runtime_ptr_pointer_global,\22a\22\0A.long 1b - ${2:c} - .\0A.popsection'


def fixture(prefix):
    text = 'target triple = "x86_64-pc-linux-gnu"\n'
    text += '@shift_global = external global i32, section ".data..ro_after_init"\n'
    text += '@pointer_global = external global ptr, section ".data..ro_after_init"\n'
    for bits in (32, 64):
        text += f'''define i{bits} @{prefix}shift{bits}(i{bits} %x) memory(none) {{
  %r = call i{bits} asm "{SHIFT}", "=r,0,~{{dirflag}},~{{fpsr}},~{{flags}}"(i{bits} %x)
  ret i{bits} %r
}}
'''
    for name, kind in (('pointer', 'ptr'), ('integer_pointer', 'i64')):
        text += f'''define {kind} @{prefix}{name}() memory(none) {{
  %r = call {kind} asm "{POINTER}", "=r,i,i,~{{dirflag}},~{{fpsr}},~{{flags}}"(i64 81985529216486895, i64 8)
  ret {kind} %r
}}
'''
    text += f'''define i64 @{prefix}wrapper(i64 %x) memory(none) {{
  %r = call i64 @{prefix}shift64(i64 %x) memory(none)
  ret i64 %r
}}
define i64 @{prefix}outer(i64 %x) memory(none) {{
  %r = call i64 @{prefix}wrapper(i64 %x) memory(none)
  ret i64 %r
}}
'''
    return text + '!ebpfos.static.calls = !{}\n'


HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>
uint32_t shift_global;
void *pointer_global;
extern int32_t __start_runtime_shift_shift_global[], __stop_runtime_shift_shift_global[];
extern int32_t __start_runtime_ptr_pointer_global[], __stop_runtime_ptr_pointer_global[];
uint32_t native_shift32(uint32_t), lifted_shift32(uint32_t);
uint64_t native_shift64(uint64_t), lifted_shift64(uint64_t);
void *native_pointer(void), *lifted_pointer(void);
uint64_t native_integer_pointer(void), lifted_integer_pointer(void);
static void patch(int32_t *first, int32_t *last, uint64_t value, unsigned width) {
  long page = sysconf(_SC_PAGESIZE);
  for (; first < last; ++first) {
    unsigned char *where = (unsigned char *)first + *first;
    uintptr_t start = (uintptr_t)where & -(uintptr_t)page;
    uintptr_t end = ((uintptr_t)where + width + page - 1) & -(uintptr_t)page;
    if (mprotect((void *)start, end-start, PROT_READ|PROT_WRITE|PROT_EXEC)) __builtin_trap();
    __builtin_memcpy(where, &value, width);
    __builtin___clear_cache((char *)where, (char *)where+width);
    if (mprotect((void *)start, end-start, PROT_READ|PROT_EXEC)) __builtin_trap();
  }
}
int main(void) {
  uint64_t state=0x29815734afa6291ULL;
  unsigned char addresses[1024];
  for (unsigned n=0; n<256; ++n) {
    shift_global=n;
    pointer_global=addresses+n;
    patch(__start_runtime_shift_shift_global,__stop_runtime_shift_shift_global,n,1);
    patch(__start_runtime_ptr_pointer_global,__stop_runtime_ptr_pointer_global,(uintptr_t)pointer_global,8);
    for (unsigned i=0; i<512; ++i) {
      const uint64_t edges[]={0,1,UINT32_MAX,UINT64_MAX,UINT64_C(1)<<63};
      state^=state<<13;state^=state>>7;state^=state<<17;
      uint64_t value=i<5?edges[i]:state;
      uint64_t expected=(uint32_t)value>>(n&31);
      if (native_shift32(value)!=lifted_shift32(value) || lifted_shift32(value)!=expected ||
          native_shift64(value)!=lifted_shift64(value) || lifted_shift64(value)!=expected ||
          native_pointer()!=lifted_pointer() || lifted_pointer()!=pointer_global ||
          native_integer_pointer()!=lifted_integer_pointer() ||
          lifted_integer_pointer()!=(uintptr_t)pointer_global) return 1;
    }
  }
  puts("524288 native patched-text comparisons pass: all immediate bytes, 32/64-bit zero extension, typed pointers");
}
'''


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='i-runtime-constants-') as directory:
        out = Path(directory)
        for name, prefix in (('native', 'native_'), ('input', 'lifted_')):
            (out / (name+'.ll')).write_text(fixture(prefix))
        command = ['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
                   '-passes=ebpfos-module-asm-return,verify', '-S']
        subprocess.run(list(map(str, (*command, out / 'input.ll', '-o', out / 'lowered.ll'))), check=True)
        lowered = (out/'lowered.ll').read_text()
        assert ' asm ' not in lowered
        assert 'load i32, ptr @shift_global' in lowered
        assert 'load ptr, ptr @pointer_global' in lowered
        assert 'memory(none)' not in lowered # Including both transitive callers and call sites.
        for name in ('native', 'lowered'):
            subprocess.run(list(map(str, ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / (name + '.ll'), '-o', out / (name + '.o')))), check=True)
        subprocess.run(list(map(str, ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lowered.ll', '-o', out / 'bpf.o'))), check=True)
        (out/'harness.c').write_text(HARNESS)
        subprocess.run(list(map(str, ('clang', '-O2', '-no-pie', out / 'harness.c', out / 'native.o', out / 'lowered.o', '-o', out / 'compare'))), check=True)
        subprocess.run(list(map(str, (out / 'compare',))), check=True)
        negative = {
            'wrong_patch_offset': fixture('bad_').replace('1b - 1 - .', '1b - 2 - .'),
            'extra_instruction': fixture('bad_').replace('shrl $$12,${0:k}', 'shrl $$12,${0:k}\\0Anotl ${0:k}'),
            'unrecognized_section': fixture('bad_').replace('runtime_shift_', 'other_shift_').replace('runtime_ptr_', 'other_ptr_'),
            'mutable_global': fixture('bad_').replace('.data..ro_after_init', '.data'),
            'missing_global': fixture('bad_').replace('runtime_shift_shift_global', 'runtime_shift_missing').replace('runtime_ptr_pointer_global', 'runtime_ptr_missing'),
            'volatile': fixture('bad_').replace(' asm ', ' asm sideeffect '),
            'extra_section': fixture('bad_').replace('.popsection', r'.popsection\0A.pushsection ignored,\22a\22\0A.byte 1\0A.popsection'),
        }
        for name, body in negative.items():
            (out/(name+'.ll')).write_text(body)
            subprocess.run(list(map(str, (*command, out / (name + '.ll'), '-o', out / (name + '-out.ll')))), check=True)
            # Offset and extra-instruction variants alter only the shift forms.
            expected = 2 if name in ('wrong_patch_offset', 'extra_instruction') else 4
            assert (out/(name+'-out.ll')).read_text().count(' asm ') == expected, name
        print('seven unsupported patch forms remain explicit assembly')
