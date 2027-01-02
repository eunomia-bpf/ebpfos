// SPDX-License-Identifier: GPL-2.0-only OR MIT
#define SEC(name) __attribute__((section(name), used))
#ifdef EXTERNAL_OFFSET
#define STORAGE extern
#else
#define STORAGE
#endif
int cpu_number __attribute__((section(".data..percpu")));
#ifdef JOINED_INDEX
extern unsigned long __per_cpu_offset[8];

SEC("syscall") int joined(void *ctx)
{
	volatile int *request = ctx;
	int cpu = request[0];
#ifdef JOINED_POINTER
	volatile int *number;
	if (request[1]) {
#ifdef INNER_NULL
		if (cpu & 2)
			number = 0;
		else
#elif defined(NESTED_CHOICE)
		if (cpu & 2)
			number = (void *)((unsigned long)&cpu_number + __per_cpu_offset[cpu ^ 1]);
		else
#endif
			number = (void *)((unsigned long)&cpu_number + __per_cpu_offset[cpu]);
	} else
#ifdef NULL_ARM
		number = 0;
#else
		number = (void *)((unsigned long)&cpu_number + __per_cpu_offset[cpu ^ 4]);
#endif
#ifdef SPLIT_GUARD
	/* Neither non-null edge dominates the read on the other path. */
	unsigned long address = (unsigned long)number;
	if (cpu & 1)
		return address ? *number : -1;
	if (!address)
		return -1;
	if (*number < 0)
		return -1;
	return *number;
#elif defined(REPEATED_GUARD)
	/* One address word guards two independent reads. */
	unsigned long address = (unsigned long)number;
	if (address != 0)
		(void)request[1];
	return address == 0 ? -1 : *number;
#elif defined(INTEGER_GUARD)
	return (unsigned long)number ? *number : -1;
#else
	return number ? *number : -1;
#endif
#else
	long index;

#ifdef BOUNDED_INDEX
	cpu &= 3;
#endif
#ifdef EXTEND_JOIN
	/* Code motion can put the sign extension after the bitmap join. */
	if (request[1])
		index = cpu & 7;
	else
		index = 7;
	index = (long)((unsigned long)index << 32) >> 32;
#elif defined(SHIFTED_INDEX)
	/* A bounded, sign-extended index on one edge, a constant on the other. */
	if (request[1])
		index = (long)((unsigned long)(cpu & 7) << 32) >> 32;
	else
		index = 7;
#else
	if (request[1])
		index = (long)cpu;
	else
		index = (long)cpu;
#endif
	unsigned long offset = __per_cpu_offset[index];
	unsigned long address = (unsigned long)&cpu_number + offset;
#ifdef DELAYED_GUARD
	/* A separate source access can precede the address test. */
	if (request[1] < 0)
		return -1;
#endif
#ifdef POINTER_GUARD
	volatile int *probe = (void *)address;
	if (!probe || *probe < 0)
		return -1;
#elif defined(INTEGER_GUARD)
#ifdef LOCAL_GUARDS
	/* Only the chosen branch tests and casts the address. */
	if (request[1])
		return address ? *(volatile int *)address : -1;
#elif !defined(DELAYED_GUARD)
	/* Both branches test the address word after the pointer cast. */
	volatile int *first = (void *)address;
	if (request[1])
		return address ? *first : -1;
#endif
	if (!address)
		return -1;
#endif
#if defined(DELAYED_GUARD) || defined(LOCAL_GUARDS)
	/* Both volatile reads use the same checked address. */
	if (*(volatile int *)address < 0)
		return -1;
#endif
	volatile int *number = (void *)address;
#if defined(UNCHECKED) || defined(INTEGER_GUARD) || defined(POINTER_GUARD)
	return *number;
#else
	return number ? *number : -1;
#endif
#endif
}
#else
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
  asm volatile("movl\t%%gs:%1,%0" : "=r"(number) : "m"(cpu_number));
 return number;
}

#endif
char _license[] SEC("license") = "GPL";
