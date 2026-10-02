// SPDX-License-Identifier: GPL-2.0-only
// Compare one ops-slot BTF prototype with its named function in one vmlinux.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <linux/btf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>

int main(int argc, char **argv)
{
	struct btf *btf;
	const struct btf_type *ops, *ptr, *expected, *actual;
	const struct btf_member *members;
	int ops_id, slot, member_id = -1, func_id = -1;
	char *end;
	bool exact;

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
	printf("%s\t%s\t%s\t%u\t%u\t",
	       exact ? "exact_type_ids" : "type_ids_differ",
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
