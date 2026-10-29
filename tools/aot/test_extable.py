"""BPF exception fixups remain scalars through native objtool and sorting."""
from pathlib import Path
import subprocess

from tools.aot.jit import objtool

ROOT = Path(__file__).resolve().parents[2]


def test_bpf_fixups_survive_both_native_sorters(tmp_path):
    source = tmp_path/'sort.c'
    source.write_text(r'''
#include <assert.h>
#include <stdint.h>
#define __noreturn __attribute__((noreturn))
#define cpu_relax() ((void)0)
#include <stdbool.h>
#include "arch/x86/include/asm/extable.h"
#define main sorttable_program_main
#include "scripts/sorttable.c"
#undef main
static uint32_t read_word(const uint32_t *p) { return *p; }
static void write_word(uint32_t n, uint32_t *p) { *p=n; }
int main(void) {
  struct exception_table_entry table[] = {
    {300, 0x7803, EX_TYPE_BPF},
    {100-12, 1000-16, EX_TYPE_DEFAULT},
    {200-24, 0x3807, EX_TYPE_BPF}
  };
  elf_parser.r=read_word; elf_parser.w=write_word;
  sort_x86_table((char *)table, sizeof(table));
  assert(table[0].insn == 100 && table[0].fixup == 996);
  assert(table[1].insn+12 == 200 && table[1].fixup == 0x3807);
  assert(table[2].insn+24 == 300 && table[2].fixup == 0x7803);
  struct exception_table_entry original=table[0];
  swap_ex_entry_fixup(&table[0], &table[2], original, 24);
  assert(table[0].fixup == 0x7803 && table[0].data == EX_TYPE_BPF);
  assert(table[2].fixup == 972 && table[2].data == EX_TYPE_DEFAULT);
  original=table[0];
  swap_ex_entry_fixup(&table[0], &table[2], original, 24);
  assert(table[0].fixup == 996 && table[0].data == EX_TYPE_DEFAULT);
  assert(table[2].fixup == 0x7803 && table[2].data == EX_TYPE_BPF);
  return 0;
}
''')
    subprocess.run(['cc', '-I'+str(ROOT/'kernel'), '-I'+str(ROOT/'kernel/tools/include'),
                    '-I'+str(ROOT/'kernel/arch/x86/include'), source,
                    ROOT/'kernel/scripts/elf-parse.c', '-pthread', '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_objtool_reads_bpf_scalar_fixup_without_a_code_relocation(tmp_path):
    build = tmp_path/'objtool'
    build.mkdir()
    subprocess.run(['make', '-s', '-C', ROOT/'kernel/tools/objtool',
                    'O='+str(build), '-j2'], check=True)
    source = tmp_path/'fault.S'
    source.write_text('''
.section .text.fault,"ax",@progbits
.globl fault
.type fault,@function
fault:
endbr64
push %rbp
mov %rsp,%rbp
.Lfault:
mov (%rdi),%rax
leave
ret
.size fault,.-fault
.section __ex_table,"a",@progbits
.balign 4
.long .Lfault-.
.long (80 << 8) | 3
.long 7
.section .note.GNU-stack,"",@progbits
''')
    output = tmp_path/'fault.o'
    subprocess.run(['clang-18', '-c', source, '-o', output], check=True)
    config = tmp_path/'config'
    config.write_text('CONFIG_UNWINDER_ORC=y\nCONFIG_X86_KERNEL_IBT=y\n')
    objtool(output, build/'objtool', config, tmp_path/'objtool.json')
