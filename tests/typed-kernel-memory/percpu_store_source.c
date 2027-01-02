// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Same original source IR for native Linux and the compiler pipeline. */
struct ebpfos_percpu_store_sample {
  unsigned long before;
  unsigned char byte, neighbor;
  unsigned short half;
  unsigned int word;
  unsigned long full, after;
};
struct store_io { struct ebpfos_percpu_store_sample input, output; };
#ifndef LOCKED_BITS_CONTROL
struct ebpfos_percpu_store_sample ebpfos_percpu_store_sample
    __attribute__((section(".data..percpu")));
unsigned long this_cpu_off __attribute__((section(".data..percpu")));
#endif

__attribute__((noinline)) unsigned int store_test(struct store_io *io) {
#if defined(REGISTER_STORE_CONTROL) || defined(IMMEDIATE_STORE_CONTROL) || defined(LOCKED_BITS_CONTROL) || defined(ARITHMETIC_CONTROL) || defined(LOGICAL_CONTROL) || defined(READ_CHOICE_CONTROL) || defined(AREA_CONTROL) || defined(XADD_CONTROL) || defined(FINITE_CHOICE_CONTROL) || defined(GS_COMPARE_CONTROL) || defined(INDEXED_STORE_CONTROL) || defined(INDEXED_ARITHMETIC_CONTROL)
  // The diagnostic interface accepts NULL; the source performs its check.
  if (!io) return 0;
#endif
#ifdef LOCKED_BITS_CONTROL
  // Instruction-family control: ordinary data, original Linux bit-update
  // constraints, two exact widths, and unchanged neighboring bytes.
  io->output=io->input;
  asm volatile("lock orb %b1,%0":"=m"(io->output.byte):"iq"(8),"m"(io->output.byte):"memory");
  asm volatile("lock andb %b1,%0":"=m"(io->output.byte):"iq"(-17),"m"(io->output.byte));
  unsigned short set=(unsigned short)(io->input.before ^ 0x55);
  unsigned short clear=(unsigned short)io->input.full;
  asm volatile("lock orw %w1,%0":"+m"(io->output.half):"r"(set):"memory");
  asm volatile("lock andw %w1,%0":"+m"(io->output.half):"r"(clear));
  return io->output.byte + io->output.half + io->output.word;
#else
  unsigned long delta;
  asm volatile("movq %%gs:%1,%0":"=r"(delta):"m"(this_cpu_off));
  struct ebpfos_percpu_store_sample *selected =
      (void *)((unsigned long)&ebpfos_percpu_store_sample + delta);
  selected->before=io->input.before;
  selected->byte=io->input.byte;
  selected->neighbor=io->input.neighbor;
  selected->half=io->input.half;
  selected->word=io->input.word;
  selected->full=io->input.full;
  selected->after=io->input.after;
#ifdef INDEXED_ARITHMETIC_CONTROL
  unsigned long index=io->input.before & 7;
  unsigned long amount=io->input.before ^ io->input.full;
  unsigned char zero=0;
#ifndef UNCHECKED_INDEXED_ARITHMETIC_CONTROL
  if (!index)
#endif
  {
    asm volatile("addq %2,%%gs:%0":
        "=m"(*(&ebpfos_percpu_store_sample.full+index)),"=@ccz"(zero):
        "re"(amount),"m"(*(&ebpfos_percpu_store_sample.full+index)));
  }
#elif defined(INDEXED_STORE_CONTROL)
  unsigned long index=io->input.before & 7;
  unsigned long value=io->input.before ^ io->input.full;
  if (!index) {
#ifdef INDEXED_IMMEDIATE_CONTROL
    asm volatile("movb $-1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.byte+index))::"memory");
    asm volatile("movw $-1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.half+index))::"memory");
    asm volatile("movl $-1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.word+index))::"memory");
    asm volatile("movq $-1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.full+index))::"memory");
#else
    asm volatile("movb %1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.byte+index)):"r"((unsigned char)value):"memory");
    asm volatile("movw %1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.half+index)):"r"((unsigned short)value):"memory");
    asm volatile("movl %1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.word+index)):"r"((unsigned)value):"memory");
    asm volatile("movq %1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.full+index)):"r"(value):"memory");
#endif
  }
#elif defined(GS_COMPARE_CONTROL)
  unsigned long desired=io->input.before ^ io->input.full;
  unsigned char fail=io->input.after & 1;
  unsigned char old8=io->input.byte ^ fail,ok8;
  unsigned short old16=io->input.half ^ fail;
  unsigned old32=io->input.word ^ fail;
  unsigned long old64=io->input.full ^ fail;
  unsigned char ok16,ok32,ok64;
  asm volatile("cmpxchgb %3,%%gs:%2":"=@ccz"(ok8),"+a"(old8),"+m"(ebpfos_percpu_store_sample.byte):"q"((unsigned char)desired):"memory","cc");
  asm volatile("cmpxchgw %3,%%gs:%2":"=@ccz"(ok16),"+a"(old16),"+m"(ebpfos_percpu_store_sample.half):"r"((unsigned short)desired):"memory","cc");
  asm volatile("cmpxchgl %3,%%gs:%2":"=@ccz"(ok32),"+a"(old32),"+m"(ebpfos_percpu_store_sample.word):"r"((unsigned)desired):"memory","cc");
  asm volatile("cmpxchgq %3,%%gs:%2":"=@ccz"(ok64),"+a"(old64),"+m"(ebpfos_percpu_store_sample.full):"r"(desired):"memory","cc");
#elif defined(FINITE_CHOICE_CONTROL)
  unsigned char zero;
  unsigned long amount=io->input.before ^ io->input.full;
  unsigned long index=(io->input.before & 1) ?
      ((io->input.before & 2) ? 2 : 3) : 0;
  asm volatile("addq %2,%%gs:%0":
      "=m"(((unsigned long *)&ebpfos_percpu_store_sample)[index]),"=@ccz"(zero):
      "re"(amount),"m"(((unsigned long *)&ebpfos_percpu_store_sample)[index]));
#elif defined(XADD_CONTROL)
  unsigned long old64=io->input.before ^ io->input.full;
  unsigned old32=(unsigned)old64;
#ifdef NARROW_XADD_CONTROL
  unsigned char old8=(unsigned char)old64;
  unsigned short old16=(unsigned short)old64;
  asm volatile("xaddb %0,%%gs:%1":"+q"(old8),"+m"(ebpfos_percpu_store_sample.byte): :"memory","cc");
  asm volatile("xaddw %0,%%gs:%1":"+r"(old16),"+m"(ebpfos_percpu_store_sample.half): :"memory","cc");
#endif
  asm volatile("xaddl %0,%%gs:%1":"+r"(old32),"+m"(ebpfos_percpu_store_sample.word): :"memory","cc");
  asm volatile("xaddq %0,%%gs:%1":"+r"(old64),"+m"(ebpfos_percpu_store_sample.full): :"memory","cc");
#elif defined(READ_CHOICE_CONTROL)
  unsigned long choice=io->input.before&1,read;
  // Two source addresses in the original object; the GS access itself
  // chooses the CPU, independently of the earlier initialization selection.
  asm volatile("movq %%gs:%1,%0":"=r"(read):
      "m"(((unsigned long *)&ebpfos_percpu_store_sample)[choice ? 2 : 0]):"memory");
#elif defined(AREA_CONTROL)
  asm volatile("incl %%gs:%0":"+m"(ebpfos_percpu_store_sample.word): :"memory");
#elif defined(LOGICAL_CONTROL)
  unsigned char zero,sign,byteZero,halfSign;
  unsigned long amount=io->input.before ^ io->input.full;
  asm volatile("orb %b1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.byte):"q"((unsigned)amount),"m"(ebpfos_percpu_store_sample.byte));
  asm volatile("andb $-128,%%gs:%0":"=m"(ebpfos_percpu_store_sample.byte):"m"(ebpfos_percpu_store_sample.byte));
  asm volatile("xorb %b2,%%gs:%0":"=m"(ebpfos_percpu_store_sample.byte),"=@ccz"(byteZero):"q"((unsigned)amount),"m"(ebpfos_percpu_store_sample.byte));
  asm volatile("orw %w1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.half):"r"((unsigned)amount),"m"(ebpfos_percpu_store_sample.half));
  asm volatile("andw $-32768,%%gs:%0":"=m"(ebpfos_percpu_store_sample.half):"m"(ebpfos_percpu_store_sample.half));
  asm volatile("xorw %w2,%%gs:%0":"=m"(ebpfos_percpu_store_sample.half),"=@ccs"(halfSign):"r"((unsigned)amount),"m"(ebpfos_percpu_store_sample.half));
  asm volatile("orl %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word):"re"((unsigned)amount),"m"(ebpfos_percpu_store_sample.word));
  asm volatile("andl $-2147483648,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word):"m"(ebpfos_percpu_store_sample.word));
  asm volatile("xorl %2,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word),"=@ccz"(zero):"r"((unsigned)amount),"m"(ebpfos_percpu_store_sample.word));
  asm volatile("orq %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full):"re"(amount),"m"(ebpfos_percpu_store_sample.full));
  asm volatile("andq $-2147483648,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full):"m"(ebpfos_percpu_store_sample.full));
  asm volatile("xorq %2,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full),"=@ccs"(sign):"r"(amount),"m"(ebpfos_percpu_store_sample.full));
#elif defined(ARITHMETIC_CONTROL)
  unsigned char zero,sign;
  unsigned long amount=io->input.before ^ io->input.full;
  asm volatile("addl %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word):"re"((unsigned)amount),"m"(ebpfos_percpu_store_sample.word));
  asm volatile("subl $-1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word):"m"(ebpfos_percpu_store_sample.word));
  asm volatile("incl %%gs:%0":"=m"(ebpfos_percpu_store_sample.word):"m"(ebpfos_percpu_store_sample.word));
  asm volatile("decl %%gs:%0":"=m"(ebpfos_percpu_store_sample.word),"=@ccz"(zero):"m"(ebpfos_percpu_store_sample.word));
  asm volatile("addq %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full):"re"(amount),"m"(ebpfos_percpu_store_sample.full));
  asm volatile("subq $-1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full):"m"(ebpfos_percpu_store_sample.full));
  asm volatile("incq %%gs:%0":"=m"(ebpfos_percpu_store_sample.full):"m"(ebpfos_percpu_store_sample.full));
  asm volatile("decq %%gs:%0":"=m"(ebpfos_percpu_store_sample.full),"=@ccs"(sign):"m"(ebpfos_percpu_store_sample.full));
#elif defined(REGISTER_STORE_CONTROL)
  unsigned long value=io->input.before ^ 0x55;
  asm volatile("movb %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.byte):"q"((unsigned char)value));
  asm volatile("movw %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.half):"r"((unsigned short)value));
  asm volatile("movl %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word):"r"((unsigned int)value));
  asm volatile("movq %1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full):"r"(value));
#else
  asm volatile("movb $255,%%gs:%0":"=m"(ebpfos_percpu_store_sample.byte));
  asm volatile("movw $65535,%%gs:%0":"=m"(ebpfos_percpu_store_sample.half));
  asm volatile("movl $-1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word));
  asm volatile("movq $-2147483648,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full));
#endif
  volatile struct ebpfos_percpu_store_sample *observe=selected;
  io->output.before=observe->before;
  io->output.byte=observe->byte;
  io->output.neighbor=observe->neighbor;
  io->output.half=observe->half;
  io->output.word=observe->word;
  io->output.full=observe->full;
  io->output.after=observe->after;
#ifdef GS_COMPARE_CONTROL
  return old8 ^ ((unsigned)old16<<16) ^ old32 ^ (unsigned)old64 ^
      (unsigned)(old64>>32) ^ (ok8 | (unsigned)ok16<<1 | (unsigned)ok32<<2 | (unsigned)ok64<<3);
#elif defined(FINITE_CHOICE_CONTROL) || defined(INDEXED_ARITHMETIC_CONTROL)
  return (unsigned)io->output.full ^ zero;
#elif defined(XADD_CONTROL)
  return old32 ^ (unsigned)old64 ^ (unsigned)(old64>>32)
#ifdef NARROW_XADD_CONTROL
      ^ old8 ^ ((unsigned)old16<<16)
#endif
      ;
#elif defined(READ_CHOICE_CONTROL)
  io->output.full=read;
  return (unsigned)read;
#elif defined(LOGICAL_CONTROL)
  return io->output.word ^ (zero | (unsigned)sign<<1 | (unsigned)byteZero<<2 | (unsigned)halfSign<<3);
#elif defined(ARITHMETIC_CONTROL)
  return io->output.word ^ (zero | (unsigned)sign<<1);
#else
  return io->output.byte + io->output.half + io->output.word;
#endif
#endif
}
