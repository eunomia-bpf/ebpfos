// SPDX-License-Identifier: GPL-2.0
/* Bounded migration writes to a frozen provider map before publication. */
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "state.h"

#ifdef EBPFOS_PIPE_LAYOUT_V2
typedef struct ebpfos_pipe_v2_state pipe_state_t;
#else
typedef struct ebpfos_pipe_v1_state pipe_state_t;
#endif

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, pipe_state_t);
} pipe_state SEC(".maps");

struct import_chunk {
	__u32 offset;
	__u32 length;
	__u8 bytes[128];
};

SEC("syscall/ebpfos_pipe_import")
int pipe_import(struct import_chunk *chunk)
{
	pipe_state_t *state;
	__u32 key = 0;
	__u8 *raw;

	if (chunk->length > sizeof(chunk->bytes) ||
	    chunk->offset > sizeof(*state) ||
	    chunk->length > sizeof(*state) - chunk->offset)
		return 22;
	state = bpf_map_lookup_elem(&pipe_state, &key);
	if (!state)
		return 2;
	raw = (__u8 *)state;
#pragma clang loop unroll(disable)
	for (__u32 i = 0; i < sizeof(chunk->bytes); ++i) {
		__u32 index = chunk->offset + i;

		if (i >= chunk->length)
			break;
		if (index >= sizeof(*state))
			return 22;
		raw[index] = chunk->bytes[i];
	}
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
