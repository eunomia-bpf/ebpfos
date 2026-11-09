// SPDX-License-Identifier: GPL-2.0-only
/* Actual pointer facts cross an integer-shaped global-call interface.
 * Unsafe variants are load-only: the normal verifier must reject them.
 */
#define SEC(name) __attribute__((section(name), used))
#define NOINLINE __attribute__((noinline))

#if CASE >= 6
NOINLINE long read_word(volatile long *raw)
{
#if CASE == 12 || CASE == 14
	return *raw;
#elif CASE == 13
	volatile long local = *raw;
	return (long)&local;
#elif CASE == 7
	*raw = 7;
	return 0;
#else
	/* Observe the spill without returning its stack address. */
	(void)*raw;
	return 0;
#endif
}
#else
NOINLINE long read_word(long raw)
{
#if CASE == 2
	return ((volatile long *)raw)[1];
#elif CASE == 4
	*(volatile long *)raw = 7;
	return 0;
#elif CASE == 5
	return *(volatile long *)raw + 1;
#else
	return *(volatile long *)raw;
#endif
}
#endif
#if CASE == 5 || CASE == 14
#if CASE == 14
NOINLINE long nested_word(volatile long *raw)
#else
NOINLINE long nested_word(long raw)
#endif
{
	return read_word(raw);
}
#endif
#if CASE >= 8
NOINLINE unsigned long probe_index(volatile long *raw, unsigned long n)
{
	(void)*raw;
	return n & (CASE == 8 ? 7 : 255);
}
#endif
#if CASE >= 15
NOINLINE volatile long *pointer_word(volatile long *raw)
{
	unsigned long n = ((unsigned long (*)(void))5)();
#if CASE == 16
	return (volatile long *)((n & 7) + 1);
#else
	return raw + (n & 1);
#endif
}
#endif
SEC("syscall") int context_control(void *context)
{
	volatile long value = 7;
#if CASE >= 15
	volatile long pair[2];
	pair[0] = 7;
	pair[1] = 9;
	return *pointer_word(pair);
#elif CASE >= 12
	long volatile alias = (long)&value;
#if CASE == 14
	return *(volatile long *)nested_word(&alias);
#else
	return *(volatile long *)read_word(&alias);
#endif
#elif CASE >= 10
	long volatile alias = (long)&value;
#if CASE == 10
	volatile unsigned char bytes[8] = {};
	/* Retain ADD rather than LLVM's aligned-base OR combination. */
	unsigned long volatile base = (unsigned long)bytes;
	return *(volatile unsigned char *)(base + ((unsigned long)alias & 7));
#else
	return *(volatile unsigned char *)((unsigned long)alias & 4095);
#endif
#elif CASE >= 8
	volatile unsigned char bytes[8] = {};
	long volatile alias = (long)&value;
	unsigned long n = ((unsigned long (*)(void))5)();
	return bytes[probe_index(&alias, n)];
#elif CASE >= 6
	/* Matching byte-memory interfaces must use actual reads and writes. */
	long volatile alias = (long)&value;
	read_word(&alias);
	return *(volatile long *)alias;
#elif CASE == 1
	/* The compiler must retain a real spill/reload of the pointer bits. */
	long volatile alias = (long)&value;
	return read_word(alias);
#elif CASE == 3
	return read_word(7);
#elif CASE == 4
	value = 0;
	read_word((long)&value);
	return value;
#elif CASE == 5
	return nested_word((long)&value);
#else
	return read_word((long)&value);
#endif
}
char LICENSE[] SEC("license") = "GPL";
