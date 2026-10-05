// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

static bool scalar_u64(struct btf *btf, int id)
{
	const struct btf_type *type;

	id = btf__resolve_type(btf, id);
	if (id <= 0)
		return false;
	type = btf__type_by_id(btf, id);
	return type && btf_kind(type) == BTF_KIND_INT && type->size == 8;
}

static bool pointer_u8(struct btf *btf, int id)
{
	const struct btf_type *type = btf__type_by_id(btf, id);

	if (!type || btf_kind(type) != BTF_KIND_PTR)
		return false;
	id = btf__resolve_type(btf, type->type);
	type = id > 0 ? btf__type_by_id(btf, id) : NULL;
	return type && btf_kind(type) == BTF_KIND_INT && type->size == 1;
}

static bool pointer_u64(struct btf *btf, int id)
{
	const struct btf_type *type = btf__type_by_id(btf, id);

	if (!type || btf_kind(type) != BTF_KIND_PTR)
		return false;
	return scalar_u64(btf, type->type);
}

static bool pointer_u32(struct btf *btf, int id)
{
	const struct btf_type *type = btf__type_by_id(btf, id);

	if (!type || btf_kind(type) != BTF_KIND_PTR)
		return false;
	id = btf__resolve_type(btf, type->type);
	type = id > 0 ? btf__type_by_id(btf, id) : NULL;
	return type && btf_kind(type) == BTF_KIND_INT && type->size == 4;
}

int main(int argc, char **argv)
{
	struct btf *btf;
	const struct btf_type *func, *proto;
	int id;

	if (argc != 3 && argc != 4)
		return 2;
	btf = btf__parse(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 1;
	id = btf__find_by_name_kind(btf, argv[2], BTF_KIND_FUNC);
	if (id <= 0)
		return 1;
	if (argc == 4) {
		bool nullary = !strcmp(argv[3], "u64-nullary");
		bool u8_output = !strcmp(argv[3], "u64-u8-pointer");
		bool u32_output = !strcmp(argv[3], "u64-u32-pointer");
		bool void_u64_pointer = !strcmp(argv[3], "void-u64-pointer");
		if (!nullary && !u8_output && !u32_output && !void_u64_pointer &&
		    strcmp(argv[3], "u64-scalar"))
			return 2;
		func = btf__type_by_id(btf, id);
		proto = func ? btf__type_by_id(btf, func->type) : NULL;
		if (!proto || btf_kind(proto) != BTF_KIND_FUNC_PROTO ||
		    btf_vlen(proto) != (nullary ? 0 : 1) ||
		    (void_u64_pointer ? proto->type != 0 :
		     !scalar_u64(btf, proto->type)) ||
		    (!nullary && !(void_u64_pointer ?
			pointer_u64(btf, btf_params(proto)[0].type) :
			u8_output ?
			pointer_u8(btf, btf_params(proto)[0].type) :
			u32_output ?
			pointer_u32(btf, btf_params(proto)[0].type) :
			scalar_u64(btf, btf_params(proto)[0].type))))
			return 1;
	}
	printf("%d\n", id);
	btf__free(btf);
	return 0;
}
