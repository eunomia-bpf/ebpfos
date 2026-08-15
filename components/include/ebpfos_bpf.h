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

#endif
