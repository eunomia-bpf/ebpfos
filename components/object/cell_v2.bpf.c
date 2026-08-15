// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"

#define CELL_V2_TAG 0x5632000000000000ULL

/* CELL V2 deliberately uses split limbs and a tag, not V1's complement. */
SEC("raw_tp/ebpfos_cell_v2")
int cell_v2(struct ebpfos_bpf_call_ctx *ctx)
{
	__u64 value;

	if ((ctx->state[1] & ~0xfffULL) != CELL_V2_TAG)
		return EBPFOS_CALL_FAULT(3);
	value = (ctx->state[0] & 0xffffULL) |
		((ctx->state[1] & 0xfffULL) << 16);
	if (ctx->method_id == EBPFOS_CELL_GET) {
		if (!(ctx->effective_rights & EBPFOS_RIGHT_READ))
			return EBPFOS_CALL_DENY(13);
		return EBPFOS_CALL_OK(value);
	}
	if (ctx->method_id == EBPFOS_CELL_ADD) {
		__u64 next;

		if (!(ctx->effective_rights & EBPFOS_RIGHT_WRITE))
			return EBPFOS_CALL_DENY(13);
		next = value + ctx->args[0];
		if (next > EBPFOS_CALL_RETURN_PAYLOAD_MASK)
			return EBPFOS_CALL_FAULT(4);
		return EBPFOS_CALL_OK(next);
	}
	return EBPFOS_CALL_DENY(22);
}

char LICENSE[] SEC("license") = "GPL";
