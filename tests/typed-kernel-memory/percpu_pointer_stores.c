// SPDX-License-Identifier: GPL-2.0-only OR MIT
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
#ifdef NARROW_ARITHMETIC_CONTROL
  unsigned char zero,sign;
  asm volatile("addb %b1,%%gs:%0":"=m"(p->byte):"q"((unsigned char)seed),"m"(p->byte));
  asm volatile("subb $-1,%%gs:%0":"=m"(p->byte):"m"(p->byte));
  asm volatile("incb %%gs:%0":"=m"(p->byte):"m"(p->byte));
  asm volatile("decb %%gs:%0":"=m"(p->byte),"=@ccz"(zero):"m"(p->byte));
  asm volatile("addw %w1,%%gs:%0":"=m"(p->half):"r"((unsigned short)(seed>>16)),"m"(p->half));
  asm volatile("subw $-1,%%gs:%0":"=m"(p->half):"m"(p->half));
  asm volatile("incw %%gs:%0":"=m"(p->half):"m"(p->half));
  asm volatile("decw %%gs:%0":"=m"(p->half),"=@ccs"(sign):"m"(p->half));
  return (unsigned)seed^(unsigned)(seed>>32)^zero^((unsigned)sign<<1);
#else
  return (unsigned)seed^(unsigned)(seed>>32);
#endif
}
