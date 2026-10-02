// SPDX-License-Identifier: GPL-2.0-only
// Report a named BTF FUNC parameter's pointer target in one ELF image.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
	struct btf *btf;
	const struct btf_type *func, *proto, *arg, *target;
	unsigned index, found = 0, func_id = 0;
	int arg_id, target_id;
	const char *target_name;

	if (argc != 4)
		return 2;
	index = strtoul(argv[3], NULL, 10);
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 3;
	for (__u32 id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		const char *name;

		if (!type || btf_kind(type) != BTF_KIND_FUNC)
			continue;
		name = btf__name_by_offset(btf, type->name_off);
		if (name && !strcmp(name, argv[2])) {
			found++;
			func_id = id;
		}
	}
	puts("function\targument_index\tstatus\tfunc_id\tproto_id\targument_count\targument_type_id\tpointee_kind\tpointee_name");
	if (found != 1) {
		printf("%s\t%u\t%s\t0\t0\t0\t0\t0\t\n", argv[2], index,
		       found ? "ambiguous_function" : "missing_function");
		goto out;
	}
	func = btf__type_by_id(btf, func_id);
	proto = btf__type_by_id(btf, func->type);
	if (!proto || btf_kind(proto) != BTF_KIND_FUNC_PROTO || index >= btf_vlen(proto)) {
		printf("%s\t%u\tmissing_argument\t%u\t%u\t0\t0\t0\t\n",
		       argv[2], index, func_id, func->type);
		goto out;
	}
	arg_id = btf__resolve_type(btf, btf_params(proto)[index].type);
	arg = arg_id > 0 ? btf__type_by_id(btf, arg_id) : NULL;
	if (!arg || btf_kind(arg) != BTF_KIND_PTR) {
		printf("%s\t%u\tnon_pointer\t%u\t%u\t%u\t%u\t0\t\n",
		       argv[2], index, func_id, func->type, btf_vlen(proto),
		       btf_params(proto)[index].type);
		goto out;
	}
	target_id = btf__resolve_type(btf, arg->type);
	target = target_id > 0 ? btf__type_by_id(btf, target_id) : NULL;
	target_name = target ? btf__name_by_offset(btf, target->name_off) : NULL;
	printf("%s\t%u\tpointer\t%u\t%u\t%u\t%u\t%u\t%s\n",
	       argv[2], index, func_id, func->type, btf_vlen(proto),
	       btf_params(proto)[index].type, target ? btf_kind(target) : 0,
	       target_name ? target_name : "");
out:
	btf__free(btf);
	return 0;
}
