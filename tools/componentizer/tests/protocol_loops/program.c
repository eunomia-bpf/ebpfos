// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "observe.h"

#ifndef KIND
#define KIND 0
#endif
#ifndef PROGRAM_SECTION
#define PROGRAM_SECTION "socket"
#endif
#if TAG == 1
#define CONTRACT __attribute__((btf_decl_tag("loop:kernel_protocol")))
#elif TAG == 2
#define CONTRACT __attribute__((btf_decl_tag("loop:unknown")))
#elif TAG == 3
#define CONTRACT __attribute__((btf_decl_tag("loop:kernel_protocol"), btf_decl_tag("loop:unknown")))
#else
#define CONTRACT
#endif

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, unsigned);
	__type(value, struct cell);
} state SEC(".maps");
#if KIND == 3 || KIND == 5
struct {
	__uint(type, BPF_MAP_TYPE_RINGBUF);
	__uint(max_entries, 4096);
} ring SEC(".maps");
#endif

CONTRACT SEC(PROGRAM_SECTION) int entry(struct __sk_buff *ctx)
{
	unsigned key = 0;
	volatile struct cell *p = bpf_map_lookup_elem(&state, &key);
	if (!p)
		return 0;
#if KIND == 1
	while (p->flag) { }
	return *(volatile unsigned long long *)((char *)p + 24);
#elif KIND == 2
	volatile unsigned long long *cursor = &p->value;
	while (p->flag) {
		if (p->flag == 2)
			cursor = (volatile unsigned long long *)((char *)p + 24);
	}
	return *cursor;
#elif KIND == 3
	while (p->flag) {
		void *reference = bpf_ringbuf_reserve(&ring, 8, 0);
		if (reference)
			break;
	}
	return 0;
#elif KIND == 4
	return p->value;
#elif KIND == 5
	while (p->flag) {
		void *reference = bpf_ringbuf_reserve(&ring, 8, 0);
		if (reference)
			bpf_ringbuf_discard(reference, 0);
	}
	return 0;
#elif KIND == 6
	/* This poll terminates even if the producer never clears the flag. */
#pragma clang loop unroll(disable)
	for (unsigned i = 0; i < 8 && p->flag; i++) { }
	return p->value;
#else
	return observe(p);
#endif
}
char _license[] SEC("license") = "GPL";
