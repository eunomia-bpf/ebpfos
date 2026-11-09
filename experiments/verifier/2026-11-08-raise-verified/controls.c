// SPDX-License-Identifier: GPL-2.0-only
/* Actual pointer facts cross an integer-shaped global-call interface.
 * Unsafe variants are load-only: the normal verifier must reject them.
 */
#define SEC(name) __attribute__((section(name), used))
#define NOINLINE __attribute__((noinline))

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
#if CASE == 5
NOINLINE long nested_word(long raw)
{
	return read_word(raw);
}
#endif
SEC("syscall") int context_control(void *context)
{
	volatile long value = 7;
#if CASE == 1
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
