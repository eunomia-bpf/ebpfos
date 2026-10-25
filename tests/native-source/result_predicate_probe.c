/* SPDX-License-Identifier: GPL-2.0-only */
typedef unsigned long word;
extern word *native_predicate_source(word, word, word, word, word, word, word, word *);
#ifdef EBPFOS_NATIVE
static word native_predicate_anchor;
__attribute__((__noinline__)) word *native_predicate_source(word a, word b, word c,
	word d, word e, word f, word g, word *out)
{
	*out = (*out * 13) ^ (a + 3*b + 5*c + 7*d + 11*e + 17*f + 19*g);
	switch (a & 3) {
	case 0: return (word *)-4095L;
	case 1: return (word *)-1L;
	case 2: return (word *)0;
	default: return &native_predicate_anchor;
	}
}
#endif
#ifdef EBPFOS_BPF
__attribute__((section("syscall"))) int result_predicate_probe(word *ctx)
{
	word state = ctx[0], out = state ^ 0x12345;
	word *result = native_predicate_source(state, state+1, state+2, state+3,
		state+4, state+5, state+6, &out);
	ctx[22] = (word)result > (word)-4096L;
	ctx[23] = out;
	ctx[24] = state;
	return 0;
}
char _license[] __attribute__((section("license"), used)) = "GPL";
#else
#ifndef EBPFOS_NATIVE
void oracle(unsigned kind, word state, word *expected)
{
	word out = state ^ 0x12345;
	word *result = native_predicate_source(state, state+1, state+2, state+3,
		state+4, state+5, state+6, &out);
	(void)kind;
	expected[0] = (word)result > (word)-4096L;
	expected[1] = out;
	expected[2] = state;
}
#endif
#endif
