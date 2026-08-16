// SPDX-License-Identifier: GPL-2.0-only
#include "file_v1.h"

#define BPF_MAP_TYPE_ARRAY 2U

#define __uint(_name, _value) int (*_name)[_value]
#define __type(_name, _value) typeof(_value) *_name
#define __always_inline inline __attribute__((always_inline))

#define EBPFOS_FILE_V1_ERR_EIO 5U
#define EBPFOS_FILE_V1_ERR_EINVAL 22U
#define EBPFOS_FILE_V1_ERR_EFBIG 27U

#define EBPFOS_FILE_V1_ALLOWED_FLAGS \
	(EBPFOS_FILE_F_APPEND | EBPFOS_FILE_F_FOREGROUND | \
	 EBPFOS_FILE_F_SHADOW | EBPFOS_FILE_F_SOURCE_SNAPSHOT)

#ifdef EBPFOS_FILE_V1_TEST_LOSSY_EXPORT
#define EBPFOS_FILE_V1_MAP ebpfos_file_lossy_state
#define EBPFOS_FILE_V1_PROGRAM ebpfos_file_lossy
#define EBPFOS_FILE_V1_SECTION "syscall/ebpfos_file_lossy"
#else
#define EBPFOS_FILE_V1_MAP ebpfos_file_v1_state
#define EBPFOS_FILE_V1_PROGRAM ebpfos_file_v1
#define EBPFOS_FILE_V1_SECTION "syscall/ebpfos_file_v1"
#endif

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, EBPFOS_FILE_V1_MAP_ENTRIES);
	__type(key, __u32);
	__type(value, union ebpfos_file_v1_value);
} EBPFOS_FILE_V1_MAP SEC(".maps");

static void *(*const bpf_map_lookup_elem)(const void *map,
					 const void *key) = (void *)1;

struct ebpfos_file_v1_plan {
	__u64 start;
	__u64 length;
	__u64 new_size;
	__u32 first_key;
	__u32 block_count;
};

static __always_inline __u32 file_v1_fault(__u32 reason)
{
	return EBPFOS_CALL_FAULT(reason);
}

static __always_inline int file_v1_header_is_zero(
	const struct ebpfos_file_v1_meta *meta)
{
	return meta->magic == 0 && meta->schema_hash == 0 &&
	       meta->generation == 0 && meta->last_sequence == 0 &&
	       meta->phase == EBPFOS_FILE_V1_VIRGIN &&
	       meta->logical_size == 0 && meta->import_target == 0 &&
	       meta->imported == 0;
}

static __always_inline int file_v1_header_is_valid(
	const struct ebpfos_file_v1_meta *meta)
{
	if (meta->magic != EBPFOS_FILE_V1_META_MAGIC ||
	    meta->schema_hash != EBPFOS_FILE_V1_SCHEMA_HASH ||
	    meta->generation == 0 ||
	    meta->logical_size > EBPFOS_FILE_V1_MAX_BYTES ||
	    meta->import_target > EBPFOS_FILE_V1_MAX_BYTES ||
	    meta->imported > meta->import_target)
		return 0;
	if (meta->phase == EBPFOS_FILE_V1_IMPORTING)
		return meta->logical_size == 0;
	if (meta->phase == EBPFOS_FILE_V1_ACTIVE)
		return meta->logical_size == meta->import_target &&
		       meta->imported == meta->import_target;
	return 0;
}

static __always_inline int file_v1_active(
	const struct ebpfos_file_v1_meta *meta)
{
	return file_v1_header_is_valid(meta) &&
	       meta->phase == EBPFOS_FILE_V1_ACTIVE;
}

static __always_inline __u32 file_v1_plan_blocks(
	struct ebpfos_file_v1_plan *plan)
{
	__u64 last;

	if (!plan->length) {
		plan->first_key = 0;
		plan->block_count = 0;
		return 0;
	}
	if (plan->start >= EBPFOS_FILE_V1_MAX_BYTES ||
	    plan->length > EBPFOS_FILE_V1_MAX_BYTES - plan->start)
		return EBPFOS_FILE_V1_ERR_EFBIG;
	last = plan->start + plan->length - 1;
	plan->first_key = 1U + (__u32)(plan->start >>
					      EBPFOS_FILE_V1_BLOCK_SHIFT);
	plan->block_count = 2U + (__u32)(last >>
						EBPFOS_FILE_V1_BLOCK_SHIFT) -
			    plan->first_key;
	if (!plan->first_key ||
	    plan->first_key > EBPFOS_FILE_V1_DATA_BLOCKS ||
	    plan->block_count > EBPFOS_FILE_V1_MAX_IO_BLOCKS ||
	    plan->first_key + plan->block_count - 1U >
		EBPFOS_FILE_V1_DATA_BLOCKS)
		return EBPFOS_FILE_V1_ERR_EFBIG;
	return 0;
}

/*
 * Validate the complete request and calculate every map value that it can
 * touch.  The caller performs all lookups after this returns and before the
 * first store, so a typed fault can never expose a partially committed write.
 */
static __always_inline __u32 file_v1_make_plan(
	const struct ebpfos_file_bpf_ctx *ctx,
	const struct ebpfos_file_v1_meta *meta,
	struct ebpfos_file_v1_plan *plan)
{
	__u64 available;
	__u32 reason;

	if (ctx->flags & ~EBPFOS_FILE_V1_ALLOWED_FLAGS)
		return EBPFOS_FILE_V1_ERR_EINVAL;
	if ((ctx->flags & (EBPFOS_FILE_F_FOREGROUND |
			   EBPFOS_FILE_F_SHADOW)) ==
	    (EBPFOS_FILE_F_FOREGROUND | EBPFOS_FILE_F_SHADOW))
		return EBPFOS_FILE_V1_ERR_EINVAL;
	if (ctx->data_size > EBPFOS_FILE_BPF_DATA_SIZE)
		return EBPFOS_FILE_V1_ERR_EFBIG;
	if (ctx->op != EBPFOS_FILE_OP_WRITE &&
	    (ctx->flags & EBPFOS_FILE_F_APPEND))
		return EBPFOS_FILE_V1_ERR_EINVAL;
	if (ctx->op != EBPFOS_FILE_OP_EXPORT_CHUNK &&
	    (ctx->flags & EBPFOS_FILE_F_SOURCE_SNAPSHOT))
		return EBPFOS_FILE_V1_ERR_EINVAL;

	plan->start = 0;
	plan->length = 0;
	plan->new_size = 0;
	plan->first_key = 0;
	plan->block_count = 0;

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_BEGIN) {
		if (ctx->offset || ctx->count || ctx->data_size ||
		    ctx->visible_size > EBPFOS_FILE_V1_MAX_BYTES)
			return ctx->visible_size > EBPFOS_FILE_V1_MAX_BYTES ?
			       EBPFOS_FILE_V1_ERR_EFBIG :
			       EBPFOS_FILE_V1_ERR_EINVAL;
		if (!file_v1_header_is_zero(meta) &&
		    !file_v1_header_is_valid(meta))
			return EBPFOS_FILE_V1_ERR_EIO;
		if (meta->generation == ~0ULL)
			return EBPFOS_FILE_V1_ERR_EIO;
		plan->new_size = ctx->visible_size;
		return 0;
	}

	if (!file_v1_header_is_valid(meta))
		return EBPFOS_FILE_V1_ERR_EIO;

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK) {
		if (meta->phase != EBPFOS_FILE_V1_IMPORTING ||
		    !ctx->count || ctx->count != ctx->data_size ||
		    ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ||
		    ctx->offset != meta->imported ||
		    ctx->count > meta->import_target - meta->imported ||
		    meta->generation == ~0ULL)
			return ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ?
			       EBPFOS_FILE_V1_ERR_EFBIG :
			       EBPFOS_FILE_V1_ERR_EINVAL;
		plan->start = ctx->offset;
		plan->length = ctx->count;
		plan->new_size = meta->import_target;
		return file_v1_plan_blocks(plan);
	}

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_END) {
		if (meta->phase != EBPFOS_FILE_V1_IMPORTING || ctx->offset ||
		    ctx->count || ctx->data_size ||
		    ctx->visible_size != meta->import_target ||
		    meta->imported != meta->import_target ||
		    meta->generation == ~0ULL)
			return EBPFOS_FILE_V1_ERR_EINVAL;
		plan->new_size = meta->import_target;
		return 0;
	}

	if (!file_v1_active(meta))
		return EBPFOS_FILE_V1_ERR_EIO;

	if (ctx->op == EBPFOS_FILE_OP_DESCRIBE) {
		if (ctx->offset || ctx->count || ctx->data_size)
			return EBPFOS_FILE_V1_ERR_EINVAL;
		plan->new_size = meta->logical_size;
		return 0;
	}

	if (ctx->op == EBPFOS_FILE_OP_READ ||
	    ctx->op == EBPFOS_FILE_OP_EXPORT_CHUNK) {
		__u64 frontier = meta->logical_size;

		if (ctx->data_size || ctx->count > EBPFOS_FILE_BPF_DATA_SIZE)
			return ctx->count > EBPFOS_FILE_BPF_DATA_SIZE ?
			       EBPFOS_FILE_V1_ERR_EFBIG :
			       EBPFOS_FILE_V1_ERR_EINVAL;
		if (ctx->flags & EBPFOS_FILE_F_SOURCE_SNAPSHOT) {
			if (ctx->visible_size > meta->logical_size)
				return EBPFOS_FILE_V1_ERR_EINVAL;
			frontier = ctx->visible_size;
		}
		available = ctx->offset < frontier ? frontier - ctx->offset : 0;
		plan->start = ctx->offset;
		plan->length = ctx->count < available ? ctx->count : available;
		plan->new_size = frontier;
		reason = file_v1_plan_blocks(plan);
		return reason;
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
			       EBPFOS_FILE_V1_ERR_EFBIG :
			       EBPFOS_FILE_V1_ERR_EINVAL;
		plan->start = meta->logical_size;
		plan->length = ctx->count;
		if (ctx->count > EBPFOS_FILE_V1_MAX_BYTES - meta->logical_size)
			return EBPFOS_FILE_V1_ERR_EFBIG;
		plan->new_size = meta->logical_size + ctx->count;
		return file_v1_plan_blocks(plan);
	}

	return EBPFOS_FILE_V1_ERR_EINVAL;
}

static __always_inline struct ebpfos_file_v1_block *file_v1_select_block(
	__u32 relative, union ebpfos_file_v1_value *block0,
	union ebpfos_file_v1_value *block1,
	union ebpfos_file_v1_value *block2,
	union ebpfos_file_v1_value *block3,
	union ebpfos_file_v1_value *block4)
{
	if (relative == 0)
		return &block0->block;
	if (relative == 1)
		return &block1->block;
	if (relative == 2)
		return &block2->block;
	if (relative == 3)
		return &block3->block;
	return &block4->block;
}

static __always_inline void file_v1_set_result(
	struct ebpfos_file_bpf_ctx *ctx, __s64 result, __u64 result_offset,
	__u64 result_visible_size, __u64 data_size)
{
	ctx->result = result;
	ctx->result_offset = result_offset;
	ctx->result_visible_size = result_visible_size;
	ctx->data_size = data_size;
}

SEC(EBPFOS_FILE_V1_SECTION)
int EBPFOS_FILE_V1_PROGRAM(struct ebpfos_file_bpf_ctx *ctx)
{
	union ebpfos_file_v1_value *meta_value = (void *)0;
	union ebpfos_file_v1_value *block0 = (void *)0;
	union ebpfos_file_v1_value *block1 = (void *)0;
	union ebpfos_file_v1_value *block2 = (void *)0;
	union ebpfos_file_v1_value *block3 = (void *)0;
	union ebpfos_file_v1_value *block4 = (void *)0;
	struct ebpfos_file_v1_plan plan = {};
	__u32 reason = 0;
	__u32 step;

	/*
	 * Keep one syntactic helper call and therefore one map relocation.  The
	 * bounded loop performs one metadata lookup followed by five saved-value
	 * lookups.  Unused slots deliberately look up key zero.  A fixed trip
	 * count keeps every saved pointer a verifier-proven, non-NULL map value;
	 * relying on scalar block_count to correlate an optional pointer with the
	 * later byte loop loses that type when loop states are joined.
	 */
#pragma clang loop unroll(disable)
	for (step = 0; step <= EBPFOS_FILE_V1_MAX_IO_BLOCKS; step++) {
		union ebpfos_file_v1_value *value;
		__u32 key = 0;

		if (step && step <= plan.block_count)
			key = plan.first_key + step - 1U;
		value = bpf_map_lookup_elem(&EBPFOS_FILE_V1_MAP, &key);
		if (!value)
			return file_v1_fault(EBPFOS_FILE_V1_ERR_EIO);
		if (!step) {
			meta_value = value;
			reason = file_v1_make_plan(ctx, &value->meta, &plan);
			if (reason)
				return file_v1_fault(reason);
		} else if (step == 1) {
			block0 = value;
		} else if (step == 2) {
			block1 = value;
		} else if (step == 3) {
			block2 = value;
		} else if (step == 4) {
			block3 = value;
		} else {
			block4 = value;
		}
	}

	/* Every possible typed-fault branch precedes the first provider store. */
	if (!meta_value || !block0 || !block1 || !block2 || !block3 ||
	    !block4)
		return file_v1_fault(EBPFOS_FILE_V1_ERR_EIO);

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_BEGIN) {
		__u32 i;

		meta_value->meta.magic = EBPFOS_FILE_V1_META_MAGIC;
		meta_value->meta.schema_hash = EBPFOS_FILE_V1_SCHEMA_HASH;
		meta_value->meta.generation++;
		/* Bind replay to the snapshot frontier carried by IMPORT_BEGIN. */
		meta_value->meta.last_sequence = ctx->sequence;
		meta_value->meta.phase = EBPFOS_FILE_V1_IMPORTING;
		meta_value->meta.logical_size = 0;
		meta_value->meta.import_target = plan.new_size;
		meta_value->meta.imported = 0;
#pragma clang loop unroll(disable)
		for (i = 0; i < 24; i++)
			meta_value->meta.reserved[i] = 0;
		file_v1_set_result(ctx, 0, 0, plan.new_size, 0);
		return EBPFOS_CALL_OK(0);
	}

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK ||
	    ctx->op == EBPFOS_FILE_OP_WRITE) {
		__u32 i;

#pragma clang loop unroll(disable)
		for (i = 0; i < plan.length; i++) {
			__u64 position = plan.start + i;
			__u32 relative = (__u32)(position >>
						EBPFOS_FILE_V1_BLOCK_SHIFT) -
					 plan.first_key + 1U;
			struct ebpfos_file_v1_block *block =
				file_v1_select_block(relative, block0, block1,
						     block2, block3, block4);

			block->bytes[position &
				     (EBPFOS_FILE_V1_BLOCK_SIZE - 1U)] =
				ctx->data[i];
		}

		meta_value->meta.generation++;
		if (ctx->op == EBPFOS_FILE_OP_IMPORT_CHUNK) {
			meta_value->meta.imported += plan.length;
			file_v1_set_result(ctx, (__s64)plan.length,
					   meta_value->meta.imported,
					   meta_value->meta.import_target, 0);
		} else {
			meta_value->meta.last_sequence = ctx->sequence;
			meta_value->meta.logical_size = plan.new_size;
			meta_value->meta.import_target = plan.new_size;
			meta_value->meta.imported = plan.new_size;
			file_v1_set_result(ctx, (__s64)plan.length,
					   plan.new_size, plan.new_size, 0);
		}
		return EBPFOS_CALL_OK(0);
	}

	if (ctx->op == EBPFOS_FILE_OP_IMPORT_END) {
		meta_value->meta.generation++;
		meta_value->meta.phase = EBPFOS_FILE_V1_ACTIVE;
		meta_value->meta.logical_size = plan.new_size;
		file_v1_set_result(ctx, 0, 0, plan.new_size, 0);
		return EBPFOS_CALL_OK(0);
	}

	if (ctx->op == EBPFOS_FILE_OP_READ ||
	    ctx->op == EBPFOS_FILE_OP_EXPORT_CHUNK) {
		__u32 i;

#pragma clang loop unroll(disable)
		for (i = 0; i < plan.length; i++) {
			__u64 position = plan.start + i;
			__u32 relative = (__u32)(position >>
						EBPFOS_FILE_V1_BLOCK_SHIFT) -
					 plan.first_key + 1U;
			struct ebpfos_file_v1_block *block =
				file_v1_select_block(relative, block0, block1,
						     block2, block3, block4);

			ctx->data[i] = block->bytes[
				position & (EBPFOS_FILE_V1_BLOCK_SIZE - 1U)];
		}
#ifdef EBPFOS_FILE_V1_TEST_LOSSY_EXPORT
		/*
		 * Test-only refinement mutant: all state transitions and declared
		 * result fields remain valid, but a non-empty EXPORT lies about one
		 * byte.  Foreground READ remains faithful.
		 */
		if (ctx->op == EBPFOS_FILE_OP_EXPORT_CHUNK && plan.length)
			ctx->data[0] ^= 1U;
#endif
		file_v1_set_result(ctx, (__s64)plan.length,
				   plan.start + plan.length, plan.new_size,
				   plan.length);
		return EBPFOS_CALL_OK(0);
	}

	/* DESCRIBE is the only remaining validated operation. */
	file_v1_set_result(ctx, 0, 0, plan.new_size, 0);
	return EBPFOS_CALL_OK(0);
}

char LICENSE[] SEC("license") = "GPL";
