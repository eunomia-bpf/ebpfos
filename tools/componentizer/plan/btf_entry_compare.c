// SPDX-License-Identifier: GPL-2.0-only
// Compare one ops-slot BTF prototype with its named function in one vmlinux.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <linux/btf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>

struct type_pair { __u32 left, right; };
struct compare_ctx {
	const struct btf *btf;
	struct type_pair *seen;
	size_t count, capacity;
	bool unresolved;
};

static bool same_name(const struct btf *btf, __u32 left, __u32 right)
{
	return !strcmp(btf__name_by_offset(btf, left),
		       btf__name_by_offset(btf, right));
}

static bool same_shape(struct compare_ctx *ctx, __u32 left, __u32 right, unsigned depth)
{
	const struct btf_type *a, *b;
	int kind;

	if (left == right)
		return true;
	if (!left || !right)
		return false;
	if (depth > 512) {
		ctx->unresolved = true;
		return false;
	}
	a = btf__type_by_id(ctx->btf, left);
	b = btf__type_by_id(ctx->btf, right);
	if (!a || !b) {
		ctx->unresolved = true;
		return false;
	}
	if (btf_is_typedef(a))
		return same_shape(ctx, a->type, right, depth + 1);
	if (btf_is_typedef(b))
		return same_shape(ctx, left, b->type, depth + 1);
	kind = btf_kind(a);
	if (kind != btf_kind(b))
		return false;
	for (size_t i = 0; i < ctx->count; i++)
		if (ctx->seen[i].left == left && ctx->seen[i].right == right)
			return true; /* A recursive type pair is checked by its enclosing fields. */
	if (ctx->count == ctx->capacity) {
		size_t capacity = ctx->capacity ? ctx->capacity * 2 : 64;
		struct type_pair *seen = realloc(ctx->seen, capacity * sizeof(*seen));
		if (!seen) {
			ctx->unresolved = true;
			return false;
		}
		ctx->seen = seen;
		ctx->capacity = capacity;
	}
	ctx->seen[ctx->count++] = (struct type_pair){left, right};
	if (kind != BTF_KIND_INT && !same_name(ctx->btf, a->name_off, b->name_off))
		return false;
	switch (kind) {
	case BTF_KIND_PTR:
	case BTF_KIND_CONST:
	case BTF_KIND_VOLATILE:
	case BTF_KIND_RESTRICT:
	case BTF_KIND_TYPE_TAG:
		return same_shape(ctx, a->type, b->type, depth + 1);
	case BTF_KIND_INT:
		return a->size == b->size &&
			btf_int_encoding(a) == btf_int_encoding(b) &&
			btf_int_bits(a) == btf_int_bits(b) &&
			btf_int_offset(a) == btf_int_offset(b);
	case BTF_KIND_FLOAT:
		return a->size == b->size;
	case BTF_KIND_FWD:
		return btf_kflag(a) == btf_kflag(b);
	case BTF_KIND_ARRAY: {
		const struct btf_array *x = btf_array(a), *y = btf_array(b);
		return x->nelems == y->nelems &&
			same_shape(ctx, x->type, y->type, depth + 1) &&
			same_shape(ctx, x->index_type, y->index_type, depth + 1);
	}
	case BTF_KIND_STRUCT:
	case BTF_KIND_UNION: {
		const struct btf_member *x = btf_members(a), *y = btf_members(b);
		if (a->size != b->size || btf_vlen(a) != btf_vlen(b) ||
		    btf_kflag(a) != btf_kflag(b))
			return false;
		for (int i = 0; i < btf_vlen(a); i++)
			if (x[i].offset != y[i].offset ||
			    !same_name(ctx->btf, x[i].name_off, y[i].name_off) ||
			    !same_shape(ctx, x[i].type, y[i].type, depth + 1))
				return false;
		return true;
	}
	case BTF_KIND_FUNC_PROTO: {
		const struct btf_param *x = btf_params(a), *y = btf_params(b);
		if (btf_vlen(a) != btf_vlen(b) ||
		    !same_shape(ctx, a->type, b->type, depth + 1))
			return false;
		for (int i = 0; i < btf_vlen(a); i++)
			if (!same_shape(ctx, x[i].type, y[i].type, depth + 1))
				return false;
		return true;
	}
	case BTF_KIND_ENUM: {
		const struct btf_enum *x = btf_enum(a), *y = btf_enum(b);
		if (a->size != b->size || btf_vlen(a) != btf_vlen(b) ||
		    btf_kflag(a) != btf_kflag(b))
			return false;
		for (int i = 0; i < btf_vlen(a); i++)
			if (x[i].val != y[i].val ||
			    !same_name(ctx->btf, x[i].name_off, y[i].name_off))
				return false;
		return true;
	}
	case BTF_KIND_ENUM64: {
		const __u32 *x = (const __u32 *)btf_enum64(a);
		const __u32 *y = (const __u32 *)btf_enum64(b);
		if (a->size != b->size || btf_vlen(a) != btf_vlen(b) ||
		    btf_kflag(a) != btf_kflag(b))
			return false;
		for (int i = 0; i < btf_vlen(a); i++)
			if (btf_enum64_value((const struct btf_enum64 *)(x + 3 * i)) !=
			    btf_enum64_value((const struct btf_enum64 *)(y + 3 * i)) ||
			    !same_name(ctx->btf, x[3 * i], y[3 * i]))
				return false;
		return true;
	}
	default:
		ctx->unresolved = true;
		return false;
	}
}

int main(int argc, char **argv)
{
	struct btf *btf;
	const struct btf_type *ops, *ptr, *expected, *actual;
	const struct btf_member *members;
	int ops_id, slot, member_id = -1, func_id = -1;
	char *end;
	bool exact;
	const char *status;

	if (argc != 5)
		return 2;
	slot = strtol(argv[3], &end, 10);
	if (*end || slot < 0)
		return 2;
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 3;
	ops_id = btf__find_by_name_kind(btf, argv[2], BTF_KIND_STRUCT);
	if (ops_id < 0)
		return 4;
	ops = btf__type_by_id(btf, ops_id);
	members = btf_members(ops);
	for (int i = 0; i < btf_vlen(ops); i++) {
		if (BTF_MEMBER_BIT_OFFSET(members[i].offset) == (__u32)slot * 64) {
			if (member_id >= 0)
				return 5;
			member_id = i;
		}
	}
	if (member_id < 0)
		return 6;
	ptr = btf__type_by_id(btf, members[member_id].type);
	if (!ptr || !btf_is_ptr(ptr))
		return 7;
	expected = btf__type_by_id(btf, ptr->type);
	if (!expected || !btf_is_func_proto(expected))
		return 8;
	for (__u32 id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		if (type && btf_is_func(type) &&
		    !strcmp(btf__name_by_offset(btf, type->name_off), argv[4])) {
			if (func_id >= 0)
				return 9;
			func_id = id;
		}
	}
	if (func_id < 0) {
		printf("missing_function\t%s\t%s\t%u\t0\t-\n",
		       btf__name_by_offset(btf, members[member_id].name_off), argv[4],
		       ptr->type);
		btf__free(btf);
		return 0;
	}
	actual = btf__type_by_id(btf, btf__type_by_id(btf, func_id)->type);
	if (!actual || !btf_is_func_proto(actual))
		return 10;
	exact = expected->type == actual->type &&
		btf_vlen(expected) == btf_vlen(actual);
	for (int i = 0; i < btf_vlen(expected) && i < btf_vlen(actual); i++)
		exact &= btf_params(expected)[i].type == btf_params(actual)[i].type;
	status = "exact_type_ids";
	if (!exact) {
		struct compare_ctx ctx = {.btf = btf};
		bool same = btf_vlen(expected) == btf_vlen(actual) &&
			same_shape(&ctx, expected->type, actual->type, 0);
		for (int i = 0; same && i < btf_vlen(expected); i++)
			same = same_shape(&ctx, btf_params(expected)[i].type,
					  btf_params(actual)[i].type, 0);
		status = same ? "structural_match_type_ids_differ" :
			ctx.unresolved ? "structural_unresolved" : "structural_mismatch";
		free(ctx.seen);
	}
	printf("%s\t%s\t%s\t%u\t%u\t",
	       status,
	       btf__name_by_offset(btf, members[member_id].name_off), argv[4],
	       ptr->type, btf__type_by_id(btf, func_id)->type);
	if (expected->type != actual->type)
		printf("return:%u:%u,", expected->type, actual->type);
	if (btf_vlen(expected) != btf_vlen(actual))
		printf("arity:%u:%u,", btf_vlen(expected), btf_vlen(actual));
	for (int i = 0; i < btf_vlen(expected) && i < btf_vlen(actual); i++)
		if (btf_params(expected)[i].type != btf_params(actual)[i].type)
			printf("arg%d:%u:%u,", i, btf_params(expected)[i].type,
			       btf_params(actual)[i].type);
	printf("\n");
	btf__free(btf);
	return 0;
}
