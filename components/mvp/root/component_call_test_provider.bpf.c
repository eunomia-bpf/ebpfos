// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"

#ifndef EBPFOS_COMPONENT_CALL_TEST_VARIANT
#error "component call test variant is required"
#endif
#if EBPFOS_COMPONENT_CALL_TEST_VARIANT != 1 && \
	EBPFOS_COMPONENT_CALL_TEST_VARIANT != 2
#error "unsupported component call test variant"
#endif

#define EBPFOS_COMPONENT_CALL_TEST_METHOD 0x5343414cULL
#define BPF_MAP_TYPE_ARRAY 2U
#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, 1);
	__type(key, __u32);
	__type(value, __u64);
} ebpfos_component_forbidden_map SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;

SEC("syscall/ebpfos_component_call_test_provider")
int ebpfos_component_call_test_provider(
	struct ebpfos_component_call_frame *frame)
{
	__u64 first, second, result;

	if (frame->version != EBPFOS_COMPONENT_CALL_ABI_VERSION ||
	    frame->flags ||
	    frame->method_id != EBPFOS_COMPONENT_CALL_TEST_METHOD ||
	    frame->input_size != 16 || frame->output_capacity < 8)
		return EBPFOS_CALL_FAULT(22);
	__builtin_memcpy(&first, frame->input, sizeof(first));
	__builtin_memcpy(&second, frame->input + sizeof(first), sizeof(second));
#if EBPFOS_COMPONENT_CALL_TEST_VARIANT == 1
	result = first + second;
#else
	result = first ^ second;
#endif
	frame->status = 0;
	frame->output_size = sizeof(result);
	__builtin_memcpy(frame->output, &result, sizeof(result));
	return EBPFOS_CALL_OK(0);
}

/* Verifier negatives: the frame input and component resource set are sealed. */
SEC("syscall/ebpfos_component_call_input_write")
int ebpfos_component_call_input_write(struct ebpfos_component_call_frame *frame)
{
	frame->input[0] = 1;
	return 0;
}

SEC("syscall/ebpfos_component_call_map")
int ebpfos_component_call_map(struct ebpfos_component_call_frame *frame)
{
	__u32 key = 0;

	(void)frame;
	return bpf_map_lookup_elem(&ebpfos_component_forbidden_map, &key) ? 0 : -2;
}

char LICENSE[] SEC("license") = "GPL";
