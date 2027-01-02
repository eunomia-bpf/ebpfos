// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
struct pending { void *guard; unsigned flags, state; };
static word flag_word(word state)
{
	return (state & 7) == 0 ? 0 : ((state & 7) == 1 ? ~0UL : state);
}

__attribute__((noinline)) word stack_flags(const void *arg, unsigned mask, unsigned state)
{
	volatile struct pending local = { (void *)0, ((word)arg >> 4) & 1, state };
	/* Keep the complete local object, as an ordinary opaque consumer does. */
	__asm__ volatile("" : : "r"(&local) : "memory");
	local.flags ^= mask;
	return ((word)local.flags << 32) | local.state;
}

#ifdef EBPFOS_BPF
__attribute__((section("syscall"))) int integer_stack_probe(word *ctx)
{
	word state = ctx[0];
	word flags = flag_word(state);
	ctx[22] = stack_flags((const void *)flags, (unsigned)(state >> 19), (unsigned)state);
	ctx[23] = flags;
	ctx[24] = ((word)(unsigned)(state >> 19) ^ ((flags >> 4) & 1));
	return 0;
}
char _license[] __attribute__((section("license"), used)) = "GPL";
#else
void oracle(unsigned kind, word state, word *out)
{
	(void)kind;
	word flags = flag_word(state);
	out[0] = stack_flags((const void *)flags, (unsigned)(state >> 19), (unsigned)state);
	out[1] = flags;
	out[2] = ((word)(unsigned)(state >> 19) ^ ((flags >> 4) & 1));
}
#endif
