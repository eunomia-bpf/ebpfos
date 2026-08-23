// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"

#define BPF_MAP_TYPE_ARRAY 2U
#define BPF_F_RDONLY_PROG (1U << 7)
#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name

#define EBPFOS_MMU_ROOT_STATE_METHOD 0x4d4d5552ULL
#define EBPFOS_MMU_ROOT_STATE_VERSION 1U

struct ebpfos_mmu_root_state {
	__u32 version;
	__u32 flags;
	__u64 root_state_id;
	__u64 generation;
	__u64 mapping_count;
	__u64 page_shift;
	__u8 mapping_set_sha256[32];
	__u8 alpha_sha256[32];
};

_Static_assert(sizeof(struct ebpfos_mmu_root_state) == 104,
	       "MMU root-state ABI drift");

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__uint(map_flags, BPF_F_RDONLY_PROG);
	__type(key, __u32);
	__type(value, struct ebpfos_mmu_root_state);
} ebpfos_mmu_root_state_arena SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;

SEC("syscall/ebpfos_mmu_root_state")
int ebpfos_mmu_root_state(struct ebpfos_component_call_frame *frame)
{
	const struct ebpfos_mmu_root_state *state;
	__u32 key = 0;

	if (frame->version != EBPFOS_COMPONENT_CALL_ABI_VERSION ||
	    frame->flags || frame->method_id != EBPFOS_MMU_ROOT_STATE_METHOD ||
	    frame->input_size ||
	    frame->output_capacity < sizeof(struct ebpfos_mmu_root_state))
		return EBPFOS_CALL_FAULT(22);
	state = bpf_map_lookup_elem(&ebpfos_mmu_root_state_arena, &key);
	if (!state || state->version != EBPFOS_MMU_ROOT_STATE_VERSION ||
	    state->flags || !state->root_state_id || !state->generation ||
	    !state->mapping_count || state->page_shift != 12)
		return EBPFOS_CALL_FAULT(71);
	frame->status = 0;
	frame->output_size = sizeof(*state);
	__builtin_memcpy(frame->output, state, sizeof(*state));
	return EBPFOS_CALL_OK(0);
}

/* Verifier negative: the sealed state arena is never writable by its owner. */
SEC("syscall/ebpfos_mmu_root_state_write")
int ebpfos_mmu_root_state_write(struct ebpfos_component_call_frame *frame)
{
	struct ebpfos_mmu_root_state *state;
	__u32 key = 0;

	(void)frame;
	state = bpf_map_lookup_elem(&ebpfos_mmu_root_state_arena, &key);
	if (!state)
		return -2;
	state->generation++;
	return 0;
}

char LICENSE[] SEC("license") = "GPL";
