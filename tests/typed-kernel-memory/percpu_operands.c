// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Instruction-family control, using the same IR in the BPF and native arms.
#ifndef CPU_NUMBER_OFFSET
#error CPU_NUMBER_OFFSET must come from the matching image BTF
#endif
__attribute__((noinline,section("syscall")))
unsigned read_cpu(void *template) {
  if (!template)return 0;
  unsigned result;
  asm volatile("movl %%gs:%1,%0":"=r"(result):
      "m"(*(unsigned *)((char *)template+CPU_NUMBER_OFFSET)));
  return result;
}
__attribute__((noinline,section("syscall")))
unsigned update_cpu(void *template) {
  if (!template)return 0;
  unsigned char zero;
  asm volatile("incl %%gs:%0":"=m"(*(unsigned *)((char *)template+CPU_NUMBER_OFFSET)),
      "=@ccz"(zero):"m"(*(unsigned *)((char *)template+CPU_NUMBER_OFFSET)));
  return zero;
}
