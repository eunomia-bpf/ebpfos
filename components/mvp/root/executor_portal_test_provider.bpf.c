// SPDX-License-Identifier: GPL-2.0-only
#include "../../file/file_v2.h"

#define BPF_MAP_TYPE_ARRAY 2U
#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name
#define __always_inline inline __attribute__((always_inline))
#define EBPFOS_EXECUTOR_PORTAL_HOLD_ITERATIONS 40960U
#ifndef EBPFOS_EXECUTOR_PORTAL_PROVIDER_VARIANT
#error "the portal provider implementation variant must be selected"
#endif
#if EBPFOS_EXECUTOR_PORTAL_PROVIDER_VARIANT != 1 && \
	EBPFOS_EXECUTOR_PORTAL_PROVIDER_VARIANT != 2
#error "unsupported portal provider implementation variant"
#endif

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, EBPFOS_FILE_V2_MAP_ENTRIES);
	__type(key, __u32);
	__type(value, union ebpfos_file_v2_value);
} ebpfos_executor_portal_test_state SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;

static __always_inline int portal_hold(
	const struct ebpfos_file_bpf_ctx *ctx,
	const union ebpfos_file_v2_value *extent)
{
	volatile __u64 delay = ctx->offset ^ ctx->count ^ 1ULL;
	__u32 i;

#pragma clang loop unroll(disable)
	for (i = 0; i < EBPFOS_EXECUTOR_PORTAL_HOLD_ITERATIONS; i++) {
		__u8 byte = extent->extent.bytes[
			i & (EBPFOS_FILE_BPF_DATA_SIZE - 1U)];
		__u64 divisor;

		divisor = ((__u64)byte << 1) | 1ULL;
		delay = (delay / divisor) ^ ((__u64)i *
					     EBPFOS_FILE_V2_FNV_PRIME);
	}
	return 0;
}

SEC("syscall/ebpfos_executor_portal_test_provider")
int ebpfos_executor_portal_test_provider(struct ebpfos_file_bpf_ctx *ctx)
{
	union ebpfos_file_v2_value *meta = (void *)0;
	union ebpfos_file_v2_value *extent = (void *)0;
	__u32 step;

#pragma clang loop unroll(disable)
	for (step = 0; step < 2; step++) {
		union ebpfos_file_v2_value *value;
		__u32 key = step;

		value = bpf_map_lookup_elem(&ebpfos_executor_portal_test_state,
					    &key);
		if (!value)
			return EBPFOS_CALL_FAULT(5);
		if (step)
			extent = value;
		else
			meta = value;
	}
	if (!meta || !extent || ctx->op != EBPFOS_FILE_OP_READ || ctx->flags ||
	    ctx->offset || ctx->count != EBPFOS_FILE_BPF_DATA_SIZE ||
	    ctx->data_size || meta->meta.magic != EBPFOS_FILE_V2_META_MAGIC ||
	    meta->meta.schema_hash != EBPFOS_FILE_V2_SCHEMA_HASH ||
	    meta->meta.phase != EBPFOS_FILE_V2_ACTIVE ||
	    meta->meta.logical_size != EBPFOS_FILE_BPF_DATA_SIZE ||
	    extent->extent.logical_offset ||
	    extent->extent.used != EBPFOS_FILE_BPF_DATA_SIZE ||
	    extent->extent.kind != EBPFOS_FILE_V2_EXTENT_DATA)
		return EBPFOS_CALL_FAULT(22);

	if (portal_hold(ctx, extent))
		return EBPFOS_CALL_FAULT(5);
#pragma clang loop unroll(disable)
	for (step = 0; step < EBPFOS_FILE_BPF_DATA_SIZE; step++) {
#if EBPFOS_EXECUTOR_PORTAL_PROVIDER_VARIANT == 1
		ctx->data[step] = extent->extent.bytes[step];
#else
		__u32 reverse = EBPFOS_FILE_BPF_DATA_SIZE - 1U - step;

		ctx->data[reverse] = extent->extent.bytes[reverse];
#endif
	}
	ctx->result = EBPFOS_FILE_BPF_DATA_SIZE;
	ctx->result_offset = EBPFOS_FILE_BPF_DATA_SIZE;
	ctx->result_visible_size = EBPFOS_FILE_BPF_DATA_SIZE;
	ctx->data_size = EBPFOS_FILE_BPF_DATA_SIZE;
	return EBPFOS_CALL_OK(0);
}

char LICENSE[] SEC("license") = "GPL";
