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
#define EBPFOS_MAX_ARGS 6
#define EBPFOS_ACTION_SHIFT 28U
#define EBPFOS_ACTION_PAYLOAD_MASK 0x0fffffffU

#define EBPFOS_CONTINUE(_payload) \
	((0U << EBPFOS_ACTION_SHIFT) | ((__u32)(_payload) & EBPFOS_ACTION_PAYLOAD_MASK))
#define EBPFOS_DENY(_errno) \
	((1U << EBPFOS_ACTION_SHIFT) | ((__u32)(_errno) & EBPFOS_ACTION_PAYLOAD_MASK))
#define EBPFOS_REDIRECT(_target) \
	((2U << EBPFOS_ACTION_SHIFT) | ((__u32)(_target) & EBPFOS_ACTION_PAYLOAD_MASK))
#define EBPFOS_OVERRIDE(_value) \
	((3U << EBPFOS_ACTION_SHIFT) | ((__u32)(_value) & EBPFOS_ACTION_PAYLOAD_MASK))
#define EBPFOS_FALLBACK() (4U << EBPFOS_ACTION_SHIFT)

/* Layout passed directly to raw-tracepoint-compatible programs. */
struct ebpfos_bpf_ctx {
	__u64 hook_id;
	__u64 generation;
	__u64 nr_args;
	__u64 args[EBPFOS_MAX_ARGS];
};

static __inline __attribute__((always_inline)) __u64
argument(const struct ebpfos_bpf_ctx *ctx, __u32 index)
{
	return index < ctx->nr_args && index < EBPFOS_MAX_ARGS ? ctx->args[index] : 0;
}

/* Generic object-call ABI v1.  Keep in lockstep with the pinned kernel UAPI. */
#define EBPFOS_CELL_GET 0U
#define EBPFOS_CELL_ADD 1U

#define EBPFOS_RIGHT_READ (1ULL << 0)
#define EBPFOS_RIGHT_WRITE (1ULL << 1)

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

#define EBPFOS_BPF_CALL_F_FOREGROUND (1ULL << 0)
#define EBPFOS_BPF_CALL_F_SHADOW (1ULL << 1)

/* Exactly twelve u64 words: accepted by RAW_TRACEPOINT context validation. */
struct ebpfos_bpf_call_ctx {
	__u64 object_id;
	__u64 contract_id;
	__u64 epoch;
	__u64 sequence;
	__u64 method_id;
	__u64 effective_rights;
	__u64 state[2];
	__u64 args[2];
	__u64 flags;
	__u64 reserved;
};

/* Mirrors the pinned kernel's already-open file-provider context. */
#define EBPFOS_FILE_OP_READ 1U
#define EBPFOS_FILE_OP_WRITE 2U
#define EBPFOS_FILE_OP_DESCRIBE 3U
#define EBPFOS_FILE_OP_EXPORT_CHUNK 4U
#define EBPFOS_FILE_OP_IMPORT_BEGIN 5U
#define EBPFOS_FILE_OP_IMPORT_CHUNK 6U
#define EBPFOS_FILE_OP_IMPORT_END 7U

#define EBPFOS_FILE_F_APPEND (1U << 0)
#define EBPFOS_FILE_F_FOREGROUND (1U << 1)
#define EBPFOS_FILE_F_SHADOW (1U << 2)
#define EBPFOS_FILE_F_SOURCE_SNAPSHOT (1U << 3)

#define EBPFOS_FILE_BPF_DATA_SIZE 1024U
#define EBPFOS_FILE_BPF_CTX_SIZE 1152U

struct ebpfos_file_bpf_ctx {
	__u32 op;
	__u32 flags;
	__u64 route_id;
	__u64 file_cookie;
	__u64 epoch;
	__u64 sequence;
	__u64 offset;
	__u64 count;
	__u64 visible_size;
	__s64 result;
	__u64 result_offset;
	__u64 result_visible_size;
	__u64 data_size;
	__u64 reserved[4];
	__u8 data[EBPFOS_FILE_BPF_DATA_SIZE];
};

_Static_assert(sizeof(struct ebpfos_file_bpf_ctx) ==
	       EBPFOS_FILE_BPF_CTX_SIZE, "file provider ABI drift");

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
