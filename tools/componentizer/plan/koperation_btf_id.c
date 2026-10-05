// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

static unsigned integer_size(const char *name)
{
	if (!strcmp(name, "u8")) return 1;
	if (!strcmp(name, "u32")) return 4;
	if (!strcmp(name, "u64") || !strcmp(name, "unsigned long")) return 8;
	return 0;
}

static bool is_void_type(struct btf *btf, unsigned id)
{
	/* libbpf's resolve_type rejects type zero, including qualified void.
	 * Follow only modifiers/typedefs here; a pointer or integer is not void. */
	for (unsigned left = btf__type_cnt(btf); id && left; left--) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		if (!type || (!btf_is_mod(type) && !btf_is_typedef(type))) return false;
		id = type->type;
	}
	return id == 0;
}

static bool matches_type(struct btf *btf, int id, char *name)
{
	const struct btf_type *type;
	size_t length = strlen(name);
	bool pointer = length && name[length - 1] == '*';
	unsigned size;

	if (pointer) name[--length] = '\0';
	size = integer_size(name);
	if (!size && strcmp(name, "void")) return false;
	if (!pointer && !size) return id == 0;
	id = btf__resolve_type(btf, id);
	type = id > 0 ? btf__type_by_id(btf, id) : NULL;
	if (pointer) {
		if (!type || btf_kind(type) != BTF_KIND_PTR) return false;
		if (!size) return is_void_type(btf, type->type);
		id = btf__resolve_type(btf, type->type);
		type = id > 0 ? btf__type_by_id(btf, id) : NULL;
	}
	return type && btf_kind(type) == BTF_KIND_INT && type->size == size;
}

static bool matches_abi(struct btf *btf, int id, const char *abi)
{
	const struct btf_type *func = btf__type_by_id(btf, id);
	const struct btf_type *proto = func ? btf__type_by_id(btf, func->type) : NULL;
	char text[128], *arguments, *end, *token;
	unsigned index = 0;

	/* Preserve the old command-line modes while consuming the C++ catalog's
	 * actual ABI declarations. This parses compiler metadata, not source/IR. */
	if (!strcmp(abi, "u64-nullary")) abi = "u64()";
	else if (!strcmp(abi, "u64-scalar")) abi = "u64(u64)";
	else if (!strcmp(abi, "u64-u8-pointer")) abi = "u64(u8*)";
	else if (!strcmp(abi, "u64-u32-pointer")) abi = "u64(u32*)";
	else if (!strcmp(abi, "void-u64-pointer")) abi = "void(u64*)";
	if (!proto || btf_kind(proto) != BTF_KIND_FUNC_PROTO || strlen(abi) >= sizeof(text))
		return false;
	strcpy(text, abi);
	arguments = strchr(text, '(');
	end = strrchr(text, ')');
	if (!arguments || !end || end < arguments || end[1]) return false;
	*arguments++ = '\0';
	*end = '\0';
	if (!matches_type(btf, proto->type, text)) return false;
	if (!*arguments) return btf_vlen(proto) == 0;
	while ((token = strsep(&arguments, ","))) {
		if (index >= btf_vlen(proto) ||
		    !matches_type(btf, btf_params(proto)[index++].type, token))
			return false;
	}
	return index == btf_vlen(proto);
}

int main(int argc, char **argv)
{
	struct btf *btf;
	int id, rc = 1;

	if (argc != 3 && argc != 4) return 2;
	btf = btf__parse(argv[1], NULL);
	if (!btf || libbpf_get_error(btf)) return 1;
	id = btf__find_by_name_kind(btf, argv[2], BTF_KIND_FUNC);
	if (id > 0 && (argc == 3 || matches_abi(btf, id, argv[3]))) {
		printf("%d\n", id);
		rc = 0;
	}
	btf__free(btf);
	return rc;
}
