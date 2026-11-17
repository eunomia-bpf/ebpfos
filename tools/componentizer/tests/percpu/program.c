// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name), used))
#ifdef EXTERNAL_OFFSET
#define STORAGE extern
#else
#define STORAGE
#endif
int cpu_number __attribute__((section(".data..percpu")));
STORAGE unsigned long this_cpu_off __attribute__((section(".data..percpu")));
#ifndef EXTERNAL_OFFSET
extern unsigned long original_offset_alias __attribute__((alias("this_cpu_off")));
#define OFFSET_SOURCE original_offset_alias
#else
#define OFFSET_SOURCE this_cpu_off
#endif

SEC("syscall") int existing(void *ctx)
{
	int number;
	asm volatile("movl %%gs:%1,%0" : "=r"(number) : "m"(cpu_number));
	return number;
}

SEC("syscall") int selected(void *ctx)
{
	unsigned long offset;
	asm volatile("movq %%gs:%1,%0" : "=r"(offset) : "m"(OFFSET_SOURCE));
	return *(volatile int *)((unsigned long)&cpu_number + offset);
}

/* Distinct source spellings become identical KOperations. Stock optimization
 * then merges the two reads, which must retain cpu_number's link coordinate. */
SEC("syscall") int merged(void *ctx)
{
 int number;
 if (*(volatile unsigned long *)ctx)
  asm volatile("movl %%gs:%1,%0" : "=r"(number) : "m"(cpu_number));
 else
  asm volatile("movl %%gs:%P1,%0" : "=r"(number) : "p"(&cpu_number));
 return number;
}

char _license[] SEC("license") = "GPL";
