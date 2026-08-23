// SPDX-License-Identifier: GPL-2.0-only
#include "ebpfos_bpf.h"

/* Test oracle: CELL V1 stores a 28-bit value plus its complement. */
SEC("component/ebpfos_cell_v1")
int cell_v1(struct ebpfos_bpf_call_ctx *ctx)
{
	__u64 value = ctx->state[0] & EBPFOS_CALL_RETURN_PAYLOAD_MASK;
	__u64 complement = ctx->state[1] & EBPFOS_CALL_RETURN_PAYLOAD_MASK;

	if (complement != ((~value) & EBPFOS_CALL_RETURN_PAYLOAD_MASK))
		return EBPFOS_CALL_FAULT(1);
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
			return EBPFOS_CALL_FAULT(2);
		return EBPFOS_CALL_OK(next);
	}
	return EBPFOS_CALL_DENY(22);
}

char LICENSE[] SEC("license") = "GPL";
