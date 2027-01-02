// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "integer_record_test.h"
extern struct record_byte record_byte(unsigned long);
extern struct record_half record_half(unsigned long);
extern struct record_word record_word(unsigned long);
extern struct record_full record_full(unsigned long);
extern struct record_bool record_bool(unsigned long);
extern struct record_nested record_nested(unsigned long);
extern struct record_array record_array(unsigned long);
extern unsigned long record_oracle(unsigned long);
extern const struct record_ops *record_ops_get(void);
struct { unsigned long first, second, actual, oracle; } state;
unsigned long bool_values[2] = {17, 31};
SEC("syscall") int probe(void *ctx)
{
	unsigned long x = state.first ^ state.second;
	struct record_nested nested = record_nested(x);
	struct record_array array = record_array(x);
	state.actual = record_byte(x).value + record_half(x).value + record_word(x).value +
		record_full(x).value + record_bool(x).value + nested.inner.value + nested.tail +
		array.value[0] + array.value[7];
	state.oracle = record_oracle(x);
	return 0;
}
SEC("syscall") int indirect(void *ctx)
{
	const struct record_ops *ops = record_ops_get();
	if (ops && ops->full) state.actual = ops->full(state.first ^ state.second).value;
	return 0;
}
SEC("syscall") int scalar_address(void *ctx)
{
	state.actual = *(unsigned long *)record_full(state.first).value;
	return 0;
}
SEC("syscall") int bool_index(void *ctx)
{
	struct record_bool value = record_bool(state.first);
	unsigned char byte;
	__builtin_memcpy(&byte, &value, 1);
	state.actual = bool_values[byte];
	return 0;
}
SEC("syscall") int pointer_record(void *ctx)
{
	const struct record_ops *ops = record_ops_get();
	if (ops && ops->pointer) {
		unsigned long *p = ops->pointer().pointer;
		if (p) state.actual = *p;
	}
	return 0;
}
char LICENSE[] SEC("license") = "GPL";
