// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"

#define CELL_V2_TAG 0x5632000000000000ULL

/*
 * Valid during shadow replay, then faults on a foreground mutation.  The
 * nucleus must treat the failed attempt as an invisible stutter and forward-
 * roll back to the prior implementation in a fresh epoch.
 */
SEC("raw_tp/ebpfos_cell_fault")
int cell_fault(struct ebpfos_bpf_call_ctx *ctx)
{
	__u64 value;

	if ((ctx->state[1] & ~0xfffULL) != CELL_V2_TAG)
		return EBPFOS_CALL_FAULT(5);
	value = (ctx->state[0] & 0xffffULL) |
		((ctx->state[1] & 0xfffULL) << 16);
	if (ctx->flags & EBPFOS_BPF_CALL_F_FOREGROUND)
		return EBPFOS_CALL_FAULT(5); /* EIO */
	if (ctx->method_id == EBPFOS_CELL_GET)
		return EBPFOS_CALL_OK(value);
	if (ctx->method_id != EBPFOS_CELL_ADD)
		return EBPFOS_CALL_DENY(22);
	if (value + ctx->args[0] > EBPFOS_CALL_RETURN_PAYLOAD_MASK)
		return EBPFOS_CALL_FAULT(6);
	return EBPFOS_CALL_OK(value + ctx->args[0]);
}

char LICENSE[] SEC("license") = "GPL";
