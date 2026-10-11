// SPDX-License-Identifier: GPL-2.0-only
// Identical IR for a formal template pointer in the native and BPF arms.
struct ebpfos_percpu_store_sample {
  unsigned long before;
  unsigned char byte,neighbor;
  unsigned short half;
  unsigned word;
  unsigned long full,after;
};
__attribute__((noinline,section("syscall")))
unsigned store_operand(struct ebpfos_percpu_store_sample *p,unsigned long seed) {
  if (!p)return 0;
  asm volatile("movq %1,%%gs:%0":"=m"(p->before):"r"(seed):"memory");
  asm volatile("movb %1,%%gs:%0":"=m"(p->neighbor):"q"((unsigned char)(seed>>8)));
  asm volatile("movb $255,%%gs:%0":"=m"(p->byte));
  asm volatile("movw %1,%%gs:%0":"=m"(p->half):"r"((unsigned short)seed));
  asm volatile("movl %1,%%gs:%0":"=m"(p->word):"r"((unsigned)~seed));
  asm volatile("movq %1,%%gs:%0":"=m"(p->full):"r"(seed^0x55));
  asm volatile("movq $-2147483648,%%gs:%0":"=m"(p->after): :"memory");
  return (unsigned)seed^(unsigned)(seed>>32);
}
