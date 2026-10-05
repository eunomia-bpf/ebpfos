// SPDX-License-Identifier: GPL-2.0-only
#include "direct-slot.h"
#define SEC(name) __attribute__((section(name), used))
struct {
	int (*type)[6]; /* BPF_MAP_TYPE_PERCPU_ARRAY */
	int (*max_entries)[1];
	unsigned *key;
	struct p_step_counts *value;
} counts SEC(".maps");
static void *(*lookup)(void *, const void *) = (void *)1;
static unsigned (*cpu_id)(void) = (void *)8;

__attribute__((noinline)) __u64 retry(struct p_step_counts *state, __u64 seed)
{
	++state->starts;
	state->cpu = cpu_id();
#if defined(P_POINTER_STEP) && !defined(P_STEP_CHILD_BODY)
	__u64 value = seed;
	volatile __u8 *base = state->bytes + 1, *cursor = base;
	do {
		__u64 index = cursor - base;
		value += index + 1;
		base[index & 1023] = value;
		++cursor;
		*(volatile __u64 *)&state->value = value;
	} while ((__u64)(cursor - base) < state->limit);
	return value;
#else
	__u64 i = 0, value = seed;
#if defined(P_DERIVED_BOUND) && !defined(P_STEP_CHILD_BODY)
	const __u64 limit = state->limit;
#endif
#if defined(P_LOOP_SNAPSHOT) && !defined(P_STEP_CHILD_BODY)
	__u64 snapshot = *(volatile __u64 *)&state->entries;
#endif
	do {
		value += ++i;
#if defined(P_LOOP_SNAPSHOT) && !defined(P_STEP_CHILD_BODY)
		value += snapshot;
#endif
#if defined(P_DERIVED_BOUND) && !defined(P_STEP_CHILD_BODY)
		*(volatile __u64 *)&state->value = value;
#endif
#ifdef P_BOUNDED_ITERATOR
		*(volatile __u64 *)&state->value = value;
#if defined(P_EARLY_ITERATOR) && !defined(P_STEP_CHILD_BODY)
		if (i >= state->limit)
			return value;
#endif
	} while (i < P_ITERATIONS);
#else
#if defined(P_DERIVED_BOUND) && !defined(P_STEP_CHILD_BODY)
	} while (i < limit);
#else
	} while (i < state->limit);
#endif
#endif
#if defined(P_MULTIPLE_ITERATORS) && !defined(P_STEP_CHILD_BODY)
	for (__u64 j = 0; j < P_ITERATIONS; ++j) {
		value += j + 1;
		*(volatile __u64 *)&state->value = value;
	}
#endif
	state->value = value;
	return value;
#endif
}

SEC("raw_tracepoint") int step_entry(__u64 *args)
{
	unsigned key = 0;
	struct p_step_counts *state = lookup(&counts, &key);
	if (!state)
		return 0;
	++state->entries;
#if defined(P_POINTER_STEP) && !defined(P_STEP_CHILD_BODY)
	if (state->entries == 1) {
		state->bytes[0] = 17;
		state->bytes[1025] = 42;
	}
#endif
	state->limit = args[0];
#ifndef P_STEP_CHILD_BODY
	extern __u64 bpf_p_step_child(__u64) SEC(".ksyms");
	__u64 child = bpf_p_step_child(args[1]);
#ifdef P_BOUNDED_ITERATOR
	__u64 child_iterations = P_ITERATIONS;
#else
	__u64 child_iterations = 65;
#endif
	if ((child >> 32) || (__u32)child !=
	    (__u32)(args[1] + child_iterations * (child_iterations + 1) / 2))
		++state->child_errors;
#endif
	__u64 value = retry(state, args[1]);
	if (state->cpu != cpu_id())
		++state->cpu_errors;
	++state->completed;
	return value;
}
char step_license[] SEC("license") = "GPL";
