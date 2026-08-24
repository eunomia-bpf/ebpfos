/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_BPF_H
#define EBPFOS_BPF_H

#ifndef __u8
typedef unsigned char __u8;
typedef unsigned short __u16;
typedef unsigned int __u32;
typedef unsigned long long __u64;
typedef signed int __s32;
typedef signed long long __s64;
#endif

#define SEC(_name) __attribute__((section(_name), used))

#define EBPFOS_CALL_RETURN_SHIFT 28U
#define EBPFOS_CALL_RETURN_PAYLOAD_MASK 0x0fffffffU
#define EBPFOS_CALL_OK(_payload) \
	((__u32)(_payload) & EBPFOS_CALL_RETURN_PAYLOAD_MASK)
#define EBPFOS_CALL_DENY(_error) \
	((1U << EBPFOS_CALL_RETURN_SHIFT) | \
	 ((__u32)(_error) & EBPFOS_CALL_RETURN_PAYLOAD_MASK))
#define EBPFOS_CALL_FAULT(_reason) \
	((2U << EBPFOS_CALL_RETURN_SHIFT) | \
	 ((__u32)(_reason) & EBPFOS_CALL_RETURN_PAYLOAD_MASK))

/* Generic, stateless, sleepable component-call frame v1. */
#define EBPFOS_COMPONENT_CALL_ABI_VERSION 1U
#define EBPFOS_COMPONENT_CALL_INPUT_SIZE 128U
#define EBPFOS_COMPONENT_CALL_OUTPUT_SIZE 128U

struct ebpfos_component_call_frame {
	__u32 version;
	__u32 flags;
	__u64 method_id;
	__u64 object_id;
	__u64 epoch;
	__u32 input_size;
	__u32 output_capacity;
	__u8 input[EBPFOS_COMPONENT_CALL_INPUT_SIZE];
	__s32 status;
	__u32 output_size;
	__u8 output[EBPFOS_COMPONENT_CALL_OUTPUT_SIZE];
};

_Static_assert(sizeof(struct ebpfos_component_call_frame) == 304,
	       "component call ABI drift");

#endif
