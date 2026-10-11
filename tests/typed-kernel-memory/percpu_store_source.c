// SPDX-License-Identifier: GPL-2.0-only
/* Same original source IR for native Linux and the compiler pipeline. */
struct ebpfos_percpu_store_sample {
  unsigned long before;
  unsigned char byte, neighbor;
  unsigned short half;
  unsigned int word;
  unsigned long full, after;
};
struct store_io { struct ebpfos_percpu_store_sample input, output; };
struct ebpfos_percpu_store_sample ebpfos_percpu_store_sample
    __attribute__((section(".data..percpu")));
unsigned long this_cpu_off __attribute__((section(".data..percpu")));

__attribute__((noinline)) unsigned int store_test(struct store_io *io) {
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
  asm volatile("movb $255,%%gs:%0":"=m"(ebpfos_percpu_store_sample.byte));
  asm volatile("movw $65535,%%gs:%0":"=m"(ebpfos_percpu_store_sample.half));
  asm volatile("movl $-1,%%gs:%0":"=m"(ebpfos_percpu_store_sample.word));
  asm volatile("movq $-2147483648,%%gs:%0":"=m"(ebpfos_percpu_store_sample.full));
  volatile struct ebpfos_percpu_store_sample *observe=selected;
  io->output.before=observe->before;
  io->output.byte=observe->byte;
  io->output.neighbor=observe->neighbor;
  io->output.half=observe->half;
  io->output.word=observe->word;
  io->output.full=observe->full;
  io->output.after=observe->after;
  return io->output.byte + io->output.half + io->output.word;
}
