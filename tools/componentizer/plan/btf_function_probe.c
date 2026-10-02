// SPDX-License-Identifier: GPL-2.0-only
// Report same-image BTF FUNC prototype IDs and their coarse LLVM ABI shape.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

static bool abi_type(const struct btf *btf, __u32 id, char text[32])
{
	const struct btf_type *type;

	if (!id) {
		strcpy(text, "void");
		return true;
	}
	for (unsigned depth = 0; depth < 64; depth++) {
		type = btf__type_by_id(btf, id);
		if (!type)
			return false;
		if (btf_is_typedef(type) || btf_is_const(type) ||
		    btf_is_volatile(type) || btf_is_restrict(type) ||
		    btf_kind(type) == BTF_KIND_TYPE_TAG) {
			id = type->type;
			continue;
		}
		if (btf_is_ptr(type)) {
			strcpy(text, "ptr");
			return true;
		}
		if (btf_is_int(type)) {
			snprintf(text, 32, "i%u", btf_int_encoding(type) & BTF_INT_BOOL ?
				 1 : btf_int_bits(type));
			return true;
		}
		if (btf_is_enum(type) || btf_is_enum64(type)) {
			snprintf(text, 32, "i%u", type->size * 8);
			return true;
		}
		if (btf_kind(type) == BTF_KIND_FLOAT) {
			if (type->size == 2)
				strcpy(text, "half");
			else if (type->size == 4)
				strcpy(text, "float");
			else if (type->size == 8)
				strcpy(text, "double");
			else
				return false;
			return true;
		}
		return false;
	}
	return false;
}

int main(int argc, char **argv)
{
	struct btf *btf;

	if (argc < 3)
		return 2;
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 3;
	puts("symbol\tstatus\tfunc_id\tproto_id\tabi_signature\treturn_type_id\targ_type_ids");
	for (int arg = 2; arg < argc; arg++) {
		const struct btf_type *func, *proto;
		int found = 0;
		__u32 func_id = 0;
		char name[32];
		bool supported;

		for (__u32 id = 1; id < btf__type_cnt(btf); id++) {
			const struct btf_type *type = btf__type_by_id(btf, id);
			if (type && btf_is_func(type) &&
			    !strcmp(btf__name_by_offset(btf, type->name_off), argv[arg])) {
				found++;
				func_id = id;
			}
		}
		if (found != 1) {
			printf("%s\t%s\t0\t0\t-\t0\t-\n", argv[arg],
			       found ? "ambiguous_function" : "missing_function");
			continue;
		}
		func = btf__type_by_id(btf, func_id);
		proto = btf__type_by_id(btf, func->type);
		if (!proto || !btf_is_func_proto(proto)) {
			printf("%s\tmissing_proto\t%u\t%u\t-\t0\t-\n",
			       argv[arg], func_id, func->type);
			continue;
		}
		supported = abi_type(btf, proto->type, name);
		printf("%s\t", argv[arg]);
		/* Print the shape after determining whether every argument is representable. */
		for (int i = 0; i < btf_vlen(proto); i++) {
			char arg_name[32];
			if (!btf_params(proto)[i].type ||
			    !abi_type(btf, btf_params(proto)[i].type, arg_name))
				supported = false;
		}
		printf("%s\t%u\t%u\t", supported ? "abi_shape" : "unsupported_abi",
		       func_id, func->type);
		if (supported) {
			printf("%s (", name);
			for (int i = 0; i < btf_vlen(proto); i++) {
				char arg_name[32];
				abi_type(btf, btf_params(proto)[i].type, arg_name);
				printf("%s%s", i ? ", " : "", arg_name);
			}
			printf(")");
		} else {
			printf("-");
		}
		printf("\t%u\t", proto->type);
		for (int i = 0; i < btf_vlen(proto); i++)
			printf("%s%u", i ? "," : "", btf_params(proto)[i].type);
		puts("");
	}
	btf__free(btf);
	return 0;
}
