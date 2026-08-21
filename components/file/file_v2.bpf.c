// SPDX-License-Identifier: GPL-2.0-only
#ifdef EBPFOS_FILE_SPLIT_V2_PROVIDER
#include "file_split_v2.h"
#else
#include "file_v2.h"
#endif

#define BPF_MAP_TYPE_ARRAY 2U

#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name
#define __always_inline inline __attribute__((always_inline))

#define EBPFOS_FILE_V2_ERR_EIO 5U
#define EBPFOS_FILE_V2_ERR_EINVAL 22U
#define EBPFOS_FILE_V2_ERR_EFBIG 27U
#define EBPFOS_FILE_V2_FAULT_DELAY_ITERATIONS (1U << 13)
#define EBPFOS_FILE_V2_CHECKSUM_BLOCK_SHIFT 5U
#define EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE \
	(1U << EBPFOS_FILE_V2_CHECKSUM_BLOCK_SHIFT)
#define EBPFOS_FILE_V2_CHECKSUM_BLOCKS \
	(EBPFOS_FILE_V2_EXTENT_SIZE / EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE)

#define EBPFOS_FILE_V2_ALLOWED_FLAGS \
	(EBPFOS_FILE_F_APPEND | EBPFOS_FILE_F_FOREGROUND | \
	 EBPFOS_FILE_F_SHADOW | EBPFOS_FILE_F_SOURCE_SNAPSHOT)

#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
#define EBPFOS_FILE_V2_MAP ebpfos_file_v2_fault_state
#define EBPFOS_FILE_V2_PROGRAM ebpfos_file_v2_fault
#define EBPFOS_FILE_V2_SECTION "syscall/ebpfos_file_v2_fault"
#define EBPFOS_FILE_V2_LOOKUP_VALUES \
	(EBPFOS_FILE_V2_MAX_IO_EXTENTS + 1U)
#elif defined(EBPFOS_FILE_SPLIT_V2_PROVIDER)
#define EBPFOS_FILE_V2_MAP ebpfos_file_split_v2_state
#define EBPFOS_FILE_V2_PROGRAM ebpfos_file_split_v2
#define EBPFOS_FILE_V2_SECTION "syscall/ebpfos_file_split_v2"
#define EBPFOS_FILE_V2_LOOKUP_VALUES EBPFOS_FILE_V2_MAX_IO_EXTENTS
#else
#define EBPFOS_FILE_V2_MAP ebpfos_file_v2_state
#define EBPFOS_FILE_V2_PROGRAM ebpfos_file_v2
#define EBPFOS_FILE_V2_SECTION "syscall/ebpfos_file_v2"
#define EBPFOS_FILE_V2_LOOKUP_VALUES EBPFOS_FILE_V2_MAX_IO_EXTENTS
#endif

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, EBPFOS_FILE_V2_MAP_ENTRIES);
	__type(key, __u32);
	__type(value, union ebpfos_file_v2_value);
} EBPFOS_FILE_V2_MAP SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;

struct ebpfos_file_v2_plan {
	__u64 start;
	__u64 length;
	__u64 next_frontier;
	__u64 result_size;
	__u32 first_key;
	__u32 extent_count;
};

struct ebpfos_file_v2_prepared {
	__u64 checksum[EBPFOS_FILE_V2_MAX_IO_EXTENTS];
	__u32 used[EBPFOS_FILE_V2_MAX_IO_EXTENTS];
};

static __always_inline __u32 file_v2_fault(__u32 reason)
{
	return EBPFOS_CALL_FAULT(reason);
}

static __always_inline int file_v2_header_is_zero(
	const struct ebpfos_file_v2_meta *meta)
{
	return meta->magic == 0 && meta->schema_hash == 0 &&
	       meta->generation == 0 && meta->last_sequence == 0 &&
	       meta->phase == EBPFOS_FILE_V2_VIRGIN &&
	       meta->logical_size == 0 && meta->import_target == 0 &&
	       meta->imported == 0;
}

static __always_inline int file_v2_header_is_valid(
	const struct ebpfos_file_v2_meta *meta)
{
	if (meta->magic != EBPFOS_FILE_V2_META_MAGIC ||
	    meta->schema_hash != EBPFOS_FILE_V2_SCHEMA_HASH ||
	    meta->generation == 0 ||
	    meta->logical_size > EBPFOS_FILE_V2_MAX_BYTES ||
	    meta->import_target > EBPFOS_FILE_V2_MAX_BYTES ||
	    meta->imported > meta->import_target)
		return 0;
	if (meta->phase == EBPFOS_FILE_V2_IMPORTING)
		return meta->logical_size == 0;
	if (meta->phase == EBPFOS_FILE_V2_ACTIVE)
		return meta->logical_size == meta->import_target &&
		       meta->imported == meta->import_target;
	return 0;
}

static __always_inline int file_v2_active(
	const struct ebpfos_file_v2_meta *meta)
{
	return file_v2_header_is_valid(meta) &&
	       meta->phase == EBPFOS_FILE_V2_ACTIVE;
}

static __always_inline __u32 file_v2_plan_extents(
	struct ebpfos_file_v2_plan *plan)
{
	__u64 last;

	if (!plan->length) {
		plan->first_key = 0;
		plan->extent_count = 0;
		return 0;
	}
	if (plan->start >= EBPFOS_FILE_V2_MAX_BYTES ||
	    plan->length > EBPFOS_FILE_V2_MAX_BYTES - plan->start)
		return EBPFOS_FILE_V2_ERR_EFBIG;
	last = plan->start + plan->length - 1;
	plan->first_key = 1U + (__u32)(plan->start >>
					      EBPFOS_FILE_V2_EXTENT_SHIFT);
	plan->extent_count = 2U + (__u32)(last >>
						EBPFOS_FILE_V2_EXTENT_SHIFT) -
			     plan->first_key;
	if (!plan->first_key ||
	    plan->first_key > EBPFOS_FILE_V2_DATA_EXTENTS ||
	    plan->extent_count > EBPFOS_FILE_V2_MAX_IO_EXTENTS ||
	    plan->first_key + plan->extent_count - 1U >
		EBPFOS_FILE_V2_DATA_EXTENTS)
		return EBPFOS_FILE_V2_ERR_EFBIG;
	return 0;
}

static __always_inline __u32 file_v2_make_plan(
	const struct ebpfos_file_bpf_ctx *ctx,
	const struct ebpfos_file_v2_meta *meta,
	struct ebpfos_file_v2_plan *plan)
{
	__u64 available;

	if (ctx->flags & ~EBPFOS_FILE_V2_ALLOWED_FLAGS)
		return EBPFOS_FILE_V2_ERR_EINVAL;
	if ((ctx->flags & (EBPFOS_FILE_F_FOREGROUND |
			   EBPFOS_FILE_F_SHADOW)) ==
	    (EBPFOS_FILE_F_FOREGROUND | EBPFOS_FILE_F_SHADOW))
		return EBPFOS_FILE_V2_ERR_EINVAL;
	if (ctx->data_size > EBPFOS_FILE_BPF_DATA_SIZE)
		return EBPFOS_FILE_V2_ERR_EFBIG;
	if (ctx->op != EBPFOS_FILE_OP_WRITE &&
	    (ctx->flags & EBPFOS_FILE_F_APPEND))
		return EBPFOS_FILE_V2_ERR_EINVAL;
	if (ctx->op != EBPFOS_FILE_OP_EXPORT_CHUNK &&
	    (ctx->flags & EBPFOS_FILE_F_SOURCE_SNAPSHOT))
		return EBPFOS_FILE_V2_ERR_EINVAL;

	plan->start = 0;
	plan->length = 0;
	plan->next_frontier = 0;
	plan->result_size = 0;
	plan->first_key = 0;
	plan->extent_count = 0;

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_BEGIN) {
		if (ctx->offset || ctx->count || ctx->data_size ||
		    ctx->visible_size > EBPFOS_FILE_V2_MAX_BYTES)
			return ctx->visible_size > EBPFOS_FILE_V2_MAX_BYTES ?
			       EBPFOS_FILE_V2_ERR_EFBIG :
			       EBPFOS_FILE_V2_ERR_EINVAL;
		if (!file_v2_header_is_zero(meta) &&
		    !file_v2_header_is_valid(meta))
			return EBPFOS_FILE_V2_ERR_EIO;
		if (meta->generation == ~0ULL)
			return EBPFOS_FILE_V2_ERR_EIO;
		plan->result_size = ctx->visible_size;
		return 0;
	}

	if (!file_v2_header_is_valid(meta))
		return EBPFOS_FILE_V2_ERR_EIO;

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK) {
		if (meta->phase != EBPFOS_FILE_V2_IMPORTING ||
		    !ctx->count || ctx->count != ctx->data_size ||
		    ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ||
		    ctx->offset != meta->imported ||
		    ctx->count > meta->import_target - meta->imported ||
		    meta->generation == ~0ULL)
			return ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ?
			       EBPFOS_FILE_V2_ERR_EFBIG :
			       EBPFOS_FILE_V2_ERR_EINVAL;
		plan->start = ctx->offset;
		plan->length = ctx->count;
		plan->next_frontier = meta->imported + ctx->count;
		plan->result_size = meta->import_target;
		return file_v2_plan_extents(plan);
	}

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_END) {
		if (meta->phase != EBPFOS_FILE_V2_IMPORTING || ctx->offset ||
		    ctx->count || ctx->data_size ||
		    ctx->visible_size != meta->import_target ||
		    meta->imported != meta->import_target ||
		    meta->generation == ~0ULL)
			return EBPFOS_FILE_V2_ERR_EINVAL;
		plan->next_frontier = meta->import_target;
		plan->result_size = meta->import_target;
		return 0;
	}

	if (!file_v2_active(meta))
		return EBPFOS_FILE_V2_ERR_EIO;

	if (ctx->op == EBPFOS_FILE_OP_DESCRIBE) {
		if (ctx->offset || ctx->count || ctx->data_size)
			return EBPFOS_FILE_V2_ERR_EINVAL;
		plan->result_size = meta->logical_size;
		return 0;
	}

	if (ctx->op == EBPFOS_FILE_OP_READ ||
	    ctx->op == EBPFOS_FILE_OP_EXPORT_CHUNK) {
		__u64 frontier = meta->logical_size;

		if (ctx->data_size || ctx->count > EBPFOS_FILE_BPF_DATA_SIZE)
			return ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ?
			       EBPFOS_FILE_V2_ERR_EFBIG :
			       EBPFOS_FILE_V2_ERR_EINVAL;
		if (ctx->flags & EBPFOS_FILE_F_SOURCE_SNAPSHOT) {
			if (ctx->visible_size > meta->logical_size)
				return EBPFOS_FILE_V2_ERR_EINVAL;
			frontier = ctx->visible_size;
		}
		available = ctx->offset < frontier ? frontier - ctx->offset : 0;
		plan->start = ctx->offset;
		plan->length = ctx->count < available ? ctx->count : available;
		plan->next_frontier = meta->logical_size;
		plan->result_size = frontier;
		return file_v2_plan_extents(plan);
	}

	if (ctx->op == EBPFOS_FILE_OP_WRITE) {
		if (!(ctx->flags & EBPFOS_FILE_F_APPEND) ||
		    ctx->count != ctx->data_size ||
		    ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ||
		    ctx->offset != ctx->visible_size ||
		    ctx->visible_size != meta->logical_size ||
		    !ctx->sequence || ctx->sequence <= meta->last_sequence ||
		    meta->generation == ~0ULL)
			return ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ?
			       EBPFOS_FILE_V2_ERR_EFBIG :
			       EBPFOS_FILE_V2_ERR_EINVAL;
		if (ctx->count > EBPFOS_FILE_V2_MAX_BYTES - meta->logical_size)
			return EBPFOS_FILE_V2_ERR_EFBIG;
		plan->start = meta->logical_size;
		plan->length = ctx->count;
		plan->next_frontier = meta->logical_size + ctx->count;
		plan->result_size = plan->next_frontier;
		return file_v2_plan_extents(plan);
	}

	return EBPFOS_FILE_V2_ERR_EINVAL;
}

static __always_inline union ebpfos_file_v2_value *file_v2_select_value(
	__u32 relative, union ebpfos_file_v2_value *extent0,
	union ebpfos_file_v2_value *extent1)
{
	return relative ? extent1 : extent0;
}

static __always_inline __u64 file_v2_checksum(
	const struct ebpfos_file_v2_extent *extent, __u32 used)
{
	__u64 checksum = EBPFOS_FILE_V2_FNV_OFFSET;
	__u32 block;
	__u32 base;
	__u32 full_blocks;
	__u32 tail;
	volatile __u32 tail_input_slot;

	if (used > EBPFOS_FILE_V2_EXTENT_SIZE)
		return checksum;
	full_blocks = used >> EBPFOS_FILE_V2_CHECKSUM_BLOCK_SHIFT;
#pragma clang loop unroll(disable)
	for (block = 0; block < full_blocks; block++) {
		__u32 i;

		base = block << EBPFOS_FILE_V2_CHECKSUM_BLOCK_SHIFT;
#pragma clang loop unroll(full)
		for (i = 0; i < EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE; i++)
			checksum = (checksum ^ extent->bytes[base + i]) *
				   EBPFOS_FILE_V2_FNV_PRIME;
	}

	base = used & ~(EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE - 1U);
	tail = used & (EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE - 1U);
	/*
	 * Keep the partial block as one loop with a verifier-visible bound of 31.
	 * Fully unrolling 32 conditional bytes creates a branch-state cross
	 * product after the full-block loop.  Materializing the absolute index
	 * also prevents LLVM from hiding the direct extent bound in pointer
	 * arithmetic.
	 */
#pragma clang loop unroll(disable)
	for (block = 0; block < tail; block++) {
		__u32 input;

		tail_input_slot = base + block;
		input = tail_input_slot;
		if (input >= EBPFOS_FILE_V2_EXTENT_SIZE)
			return extent->checksum ^ 1ULL;
		checksum = (checksum ^ extent->bytes[input]) *
			   EBPFOS_FILE_V2_FNV_PRIME;
	}
	return checksum;
}

#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
static __always_inline __u64 file_v2_ctx_checksum(
	const struct ebpfos_file_bpf_ctx *ctx, __u32 used)
{
	__u64 checksum = EBPFOS_FILE_V2_FNV_OFFSET;
	__u32 block;
	__u32 base;
	__u32 full_blocks;
	__u32 tail;
	volatile __u32 tail_input_slot;

	if (used > EBPFOS_FILE_BPF_DATA_SIZE)
		return checksum;
	full_blocks = used >> EBPFOS_FILE_V2_CHECKSUM_BLOCK_SHIFT;
#pragma clang loop unroll(disable)
	for (block = 0; block < full_blocks; block++) {
		__u32 i;

		base = block << EBPFOS_FILE_V2_CHECKSUM_BLOCK_SHIFT;
#pragma clang loop unroll(full)
		for (i = 0; i < EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE; i++)
			checksum = (checksum ^ ctx->data[base + i]) *
				   EBPFOS_FILE_V2_FNV_PRIME;
	}

	base = used & ~(EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE - 1U);
	tail = used & (EBPFOS_FILE_V2_CHECKSUM_BLOCK_SIZE - 1U);
#pragma clang loop unroll(disable)
	for (block = 0; block < tail; block++) {
		__u32 input;

		tail_input_slot = base + block;
		input = tail_input_slot;
		if (input >= EBPFOS_FILE_BPF_DATA_SIZE)
			return checksum ^ 1ULL;
		checksum = (checksum ^ ctx->data[input]) *
			   EBPFOS_FILE_V2_FNV_PRIME;
	}
	return checksum;
}
#endif

static __always_inline __u32 file_v2_extent_used(__u64 frontier,
						  __u64 base)
{
	__u64 remaining;

	if (frontier <= base)
		return 0;
	remaining = frontier - base;
	return remaining < EBPFOS_FILE_V2_EXTENT_SIZE ?
	       (__u32)remaining : EBPFOS_FILE_V2_EXTENT_SIZE;
}

static __always_inline __u32 file_v2_validate_extent(
	const struct ebpfos_file_v2_extent *extent, __u64 base,
	__u32 expected_used, __u64 max_generation)
{
	if (!expected_used)
		return 0;
	if (extent->logical_offset != base ||
	    extent->used != expected_used ||
	    extent->kind != EBPFOS_FILE_V2_EXTENT_DATA ||
	    !extent->generation || extent->generation > max_generation)
		return EBPFOS_FILE_V2_ERR_EIO;
	if (file_v2_checksum(extent, expected_used) != extent->checksum)
		return EBPFOS_FILE_V2_ERR_EIO;
	return 0;
}

/*
 * Validate every existing extent and precompute every post-mutation checksum.
 * This function performs no stores, preserving the no-partial-fault boundary.
 */
static __always_inline __u32 file_v2_prepare_extents(
	const struct ebpfos_file_bpf_ctx *ctx,
	const struct ebpfos_file_v2_meta *meta,
	const struct ebpfos_file_v2_plan *plan,
	union ebpfos_file_v2_value *extent0,
	union ebpfos_file_v2_value *extent1,
	struct ebpfos_file_v2_prepared *prepared, int mutation)
{
	__u64 existing_frontier = mutation ? plan->start : meta->logical_size;
	__u32 relative;

#pragma clang loop unroll(disable)
	for (relative = 0; relative < EBPFOS_FILE_V2_MAX_IO_EXTENTS;
	     relative++) {
		union ebpfos_file_v2_value *value;
		__u64 base;
		__u32 expected_used;
		__u32 reason;

		if (relative >= plan->extent_count)
			break;
		value = file_v2_select_value(relative, extent0, extent1);
		base = ((__u64)(plan->first_key - 1U + relative)) <<
		       EBPFOS_FILE_V2_EXTENT_SHIFT;
		expected_used = file_v2_extent_used(existing_frontier, base);
		reason = file_v2_validate_extent(&value->extent, base,
						 expected_used,
						 meta->generation);
		if (reason)
			return reason;

		if (mutation) {
			__u32 final_used =
				file_v2_extent_used(plan->next_frontier, base);
			__u64 checksum;
			__u32 input_base = 0;
			volatile __u32 input_end_slot;
			__u32 input_end;
			__u32 appended;
			__u32 input;

			if (final_used < expected_used ||
			    final_used > EBPFOS_FILE_V2_EXTENT_SIZE)
				return EBPFOS_FILE_V2_ERR_EIO;
			/*
			 * Keep the ctx offset as an explicitly non-negative u32.  LLVM
			 * otherwise reassociates base + i - plan->start into a possibly
			 * negative ctx pointer before the verifier sees the guards below.
			 */
			if (base > plan->start) {
				__u64 gap = base - plan->start;

				if (gap > EBPFOS_FILE_BPF_DATA_SIZE)
					return EBPFOS_FILE_V2_ERR_EIO;
				input_base = (__u32)gap;
			}
			appended = final_used - expected_used;
			/* Every extent selected by a nonempty append owns a new byte. */
			if (!appended || input_base > plan->length ||
			    appended > plan->length - input_base ||
			    input_base >= EBPFOS_FILE_BPF_DATA_SIZE ||
			    appended > EBPFOS_FILE_BPF_DATA_SIZE - input_base)
				return EBPFOS_FILE_V2_ERR_EIO;
			input = input_base;
			/* Preserve the absolute end bound in the verifier-visible ELF. */
			input_end_slot = input_base + appended;
			input_end = input_end_slot;
			if (input_end <= input_base ||
			    input_end > EBPFOS_FILE_BPF_DATA_SIZE)
				return EBPFOS_FILE_V2_ERR_EIO;

			/*
			 * validate_extent() established that the stored checksum is the
			 * FNV state after the immutable old prefix.  Continue from that
			 * state over only the newly appended bytes.  Rehashing the old
			 * prefix with an i < expected_used branch is equivalent, but makes
			 * the verifier explore a different branch at every byte.
			 */
			checksum = expected_used ? value->extent.checksum :
				   EBPFOS_FILE_V2_FNV_OFFSET;
	#pragma clang loop unroll(disable)
			for (; input < input_end; input++)
				checksum = (checksum ^ ctx->data[input]) *
					   EBPFOS_FILE_V2_FNV_PRIME;
			prepared->checksum[relative] = checksum;
			prepared->used[relative] = final_used;
		}
	}
	return 0;
}

static __always_inline void file_v2_set_result(
	struct ebpfos_file_bpf_ctx *ctx, __s64 result, __u64 result_offset,
	__u64 result_visible_size, __u64 data_size)
{
	ctx->result = result;
	ctx->result_offset = result_offset;
	ctx->result_visible_size = result_visible_size;
	ctx->data_size = data_size;
}

#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
/*
 * The valid faulting call has already passed request, metadata, and extent
 * validation before reaching this function.  Only a foreground WRITE is
 * counted.  Once the publication marker is present, calls acquired before
 * the nucleus fences E3 continue through the ordinary canonical commit path.
 */
static __always_inline __u32 file_v2_maybe_inject_fault(
	const struct ebpfos_file_bpf_ctx *ctx,
	const struct ebpfos_file_v2_plan *plan,
	volatile struct ebpfos_file_v2_forensic *forensic)
{
	__u64 next_ordinal;
	__u64 digest;
	__u32 payload_size;
	__u32 i;

	if (ctx->op != EBPFOS_FILE_OP_WRITE ||
	    !(ctx->flags & EBPFOS_FILE_F_FOREGROUND))
		return 0;

	if (forensic->config_magic != EBPFOS_FILE_V2_FORENSIC_CONFIG_MAGIC ||
	    forensic->config_version !=
		EBPFOS_FILE_V2_FORENSIC_CONFIG_VERSION ||
	    !forensic->fault_ordinal)
		return file_v2_fault(EBPFOS_FILE_V2_ERR_EIO);

	/* A published poison is one-shot; pre-admitted calls remain usable. */
	if (forensic->runtime_magic ==
	    EBPFOS_FILE_V2_FORENSIC_RUNTIME_MAGIC)
		return 0;
	if (forensic->runtime_magic || forensic->runtime_generation ||
	    forensic->foreground_writes == ~0ULL ||
	    forensic->foreground_writes >= forensic->fault_ordinal)
		return file_v2_fault(EBPFOS_FILE_V2_ERR_EIO);

	next_ordinal = forensic->foreground_writes + 1;
	if (next_ordinal != forensic->fault_ordinal) {
		forensic->foreground_writes = next_ordinal;
		return 0;
	}

	if (plan->length > EBPFOS_FILE_BPF_DATA_SIZE)
		return file_v2_fault(EBPFOS_FILE_V2_ERR_EIO);
	payload_size = plan->length < EBPFOS_FILE_V2_FORENSIC_PAYLOAD_SIZE ?
		       (__u32)plan->length :
		       EBPFOS_FILE_V2_FORENSIC_PAYLOAD_SIZE;
	digest = file_v2_ctx_checksum(ctx, (__u32)plan->length);
#pragma clang loop unroll(disable)
	for (i = 0; i < payload_size; i++)
		forensic->payload[i] = ctx->data[i];
#pragma clang loop unroll(disable)
	for (; i < EBPFOS_FILE_V2_FORENSIC_PAYLOAD_SIZE; i++)
		forensic->payload[i] = 0;

	/*
	 * Build the complete witness first.  All stores are volatile to retain
	 * source order, and the aligned runtime_magic store is deliberately last.
	 */
	forensic->foreground_writes = next_ordinal;
	forensic->runtime_generation = 1;
	forensic->route_id = ctx->route_id;
	forensic->epoch = ctx->epoch;
	forensic->sequence = ctx->sequence;
	forensic->file_cookie = ctx->file_cookie;
	forensic->visible_size = ctx->visible_size;
	forensic->count = ctx->count;
	forensic->offset = ctx->offset;
	forensic->payload_digest = digest;
	forensic->payload_size = payload_size;
	forensic->flags = ctx->flags;
	(void)__sync_lock_test_and_set(
		&forensic->runtime_magic,
		EBPFOS_FILE_V2_FORENSIC_RUNTIME_MAGIC);

	/*
	 * Preserve a real mutation-to-return window.  The volatile, payload-fed
	 * recurrence cannot be folded or hoisted ahead of the publication store.
	 */
	{
		volatile __u64 delay = digest | 1ULL;

#pragma clang loop unroll(disable)
		for (i = 0; i < EBPFOS_FILE_V2_FAULT_DELAY_ITERATIONS; i++) {
			__u32 index = i & 63U;
			__u8 byte = ctx->data[index];
			__u64 divisor = ((__u64)byte << 1) | 1ULL;

			delay = (delay / divisor) ^ digest ^
				((__u64)i * EBPFOS_FILE_V2_FNV_PRIME);
		}
	}

	return file_v2_fault(EBPFOS_FILE_V2_FAULT_REASON);
}
#endif

SEC(EBPFOS_FILE_V2_SECTION)
int EBPFOS_FILE_V2_PROGRAM(struct ebpfos_file_bpf_ctx *ctx)
{
	union ebpfos_file_v2_value *meta_value = (void *)0;
	union ebpfos_file_v2_value *extent0 = (void *)0;
	union ebpfos_file_v2_value *extent1 = (void *)0;
#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
	union ebpfos_file_v2_value *forensic_value = (void *)0;
#endif
	struct ebpfos_file_v2_prepared prepared = {};
	struct ebpfos_file_v2_plan plan = {};
	__u32 reason = 0;
	__u32 step;

	/*
	 * One helper call site and one relocation.  V2 executes it three times;
	 * E3 executes it once more for the fixed forensic key.  Key zero fills
	 * unused slots so both saved extent pointers remain verifier-proven,
	 * non-NULL map values after the loop-state join.
	 */
#pragma clang loop unroll(disable)
	for (step = 0; step <= EBPFOS_FILE_V2_LOOKUP_VALUES; step++) {
		union ebpfos_file_v2_value *value;
		__u32 key = 0;

		if (step && step <= plan.extent_count)
			key = plan.first_key + step - 1U;
#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
		if (step == EBPFOS_FILE_V2_LOOKUP_VALUES)
			key = EBPFOS_FILE_V2_FORENSIC_KEY;
#endif
		value = bpf_map_lookup_elem(&EBPFOS_FILE_V2_MAP, &key);
		if (!value)
			return file_v2_fault(EBPFOS_FILE_V2_ERR_EIO);
		if (!step) {
			meta_value = value;
			reason = file_v2_make_plan(ctx, &value->meta, &plan);
			if (reason)
				return file_v2_fault(reason);
		} else if (step == 1) {
			extent0 = value;
		} else if (step <= EBPFOS_FILE_V2_MAX_IO_EXTENTS) {
			extent1 = value;
#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
		} else {
			forensic_value = value;
#endif
		}
	}

	if (!meta_value || !extent0 || !extent1)
		return file_v2_fault(EBPFOS_FILE_V2_ERR_EIO);
#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
	if (!forensic_value)
		return file_v2_fault(EBPFOS_FILE_V2_ERR_EIO);
#endif

	if (plan.extent_count) {
		int mutation = ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK ||
			       ctx->op == EBPFOS_FILE_OP_WRITE;
		reason = file_v2_prepare_extents(ctx, &meta_value->meta, &plan,
						 extent0, extent1, &prepared,
						 mutation);
		if (reason)
			return file_v2_fault(reason);
	}

#ifdef EBPFOS_FILE_V2_FAULT_PROVIDER
	reason = file_v2_maybe_inject_fault(ctx, &plan,
					    &forensic_value->forensic);
	if (reason)
		return reason;
#endif

	/*
	 * Every remaining typed-fault branch is above the first canonical or
	 * context store.  E3's injected fault above changes only the dedicated
	 * forensic element and returns before this canonical commit boundary.
	 */
	if (ctx->op == EBPFOS_FILE_OP_IMPORT_BEGIN) {
		__u32 i;

		meta_value->meta.magic = EBPFOS_FILE_V2_META_MAGIC;
		meta_value->meta.schema_hash = EBPFOS_FILE_V2_SCHEMA_HASH;
		meta_value->meta.generation++;
		/* Bind replay to the snapshot frontier carried by IMPORT_BEGIN. */
		meta_value->meta.last_sequence = ctx->sequence;
		meta_value->meta.phase = EBPFOS_FILE_V2_IMPORTING;
		meta_value->meta.logical_size = 0;
		meta_value->meta.import_target = plan.result_size;
		meta_value->meta.imported = 0;
#pragma clang loop unroll(disable)
		for (i = 0; i < EBPFOS_FILE_V2_META_CLEAR_WORDS; i++)
			meta_value->meta.reserved[i] = 0;
		file_v2_set_result(ctx, 0, 0, plan.result_size, 0);
		return EBPFOS_CALL_OK(0);
	}

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK ||
	    ctx->op == EBPFOS_FILE_OP_WRITE) {
		__u64 next_generation = meta_value->meta.generation + 1;
		__u32 i;

#pragma clang loop unroll(disable)
		for (i = 0; i < plan.length; i++) {
			__u64 position = plan.start + i;
			__u32 relative = (__u32)(position >>
						EBPFOS_FILE_V2_EXTENT_SHIFT) -
					 plan.first_key + 1U;
			union ebpfos_file_v2_value *value =
				file_v2_select_value(relative, extent0, extent1);

			value->extent.bytes[position &
				(EBPFOS_FILE_V2_EXTENT_SIZE - 1U)] = ctx->data[i];
		}

#pragma clang loop unroll(disable)
		for (i = 0; i < EBPFOS_FILE_V2_MAX_IO_EXTENTS; i++) {
			union ebpfos_file_v2_value *value;

			if (i >= plan.extent_count)
				break;
			value = file_v2_select_value(i, extent0, extent1);

			value->extent.logical_offset =
				((__u64)(plan.first_key - 1U + i)) <<
				EBPFOS_FILE_V2_EXTENT_SHIFT;
			value->extent.checksum = prepared.checksum[i];
			value->extent.generation = next_generation;
			value->extent.used = prepared.used[i];
			value->extent.kind = EBPFOS_FILE_V2_EXTENT_DATA;
		}

		meta_value->meta.generation = next_generation;
		if (ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK) {
			meta_value->meta.imported = plan.next_frontier;
			file_v2_set_result(ctx, (__s64)plan.length,
					   plan.next_frontier,
					   plan.result_size, 0);
		} else {
			meta_value->meta.last_sequence = ctx->sequence;
			meta_value->meta.logical_size = plan.next_frontier;
			meta_value->meta.import_target = plan.next_frontier;
			meta_value->meta.imported = plan.next_frontier;
			file_v2_set_result(ctx, (__s64)plan.length,
					   plan.next_frontier,
					   plan.result_size, 0);
		}
		return EBPFOS_CALL_OK(0);
	}

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_END) {
		meta_value->meta.generation++;
		meta_value->meta.phase = EBPFOS_FILE_V2_ACTIVE;
		meta_value->meta.logical_size = plan.next_frontier;
		file_v2_set_result(ctx, 0, 0, plan.result_size, 0);
		return EBPFOS_CALL_OK(0);
	}

	if (ctx->op == EBPFOS_FILE_OP_READ ||
	    ctx->op == EBPFOS_FILE_OP_EXPORT_CHUNK) {
		__u32 i;

#pragma clang loop unroll(disable)
		for (i = 0; i < plan.length; i++) {
			__u64 position = plan.start + i;
			__u32 relative = (__u32)(position >>
						EBPFOS_FILE_V2_EXTENT_SHIFT) -
					 plan.first_key + 1U;
			union ebpfos_file_v2_value *value =
				file_v2_select_value(relative, extent0, extent1);

			ctx->data[i] = value->extent.bytes[
				position & (EBPFOS_FILE_V2_EXTENT_SIZE - 1U)];
		}
		file_v2_set_result(ctx, (__s64)plan.length,
				   plan.start + plan.length, plan.result_size,
				   plan.length);
		return EBPFOS_CALL_OK(0);
	}

	/* DESCRIBE is the only remaining validated operation. */
	file_v2_set_result(ctx, 0, 0, plan.result_size, 0);
	return EBPFOS_CALL_OK(0);
}

char LICENSE[] SEC("license") = "GPL";
