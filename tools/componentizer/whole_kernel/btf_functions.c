// SPDX-License-Identifier: GPL-2.0-only
// Print the FUNC names that the matching image can resolve as typed imports.
#include <bpf/btf.h>
struct bpf_ebpfos_field_access;
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>

int main(int argc, char **argv)
{
	struct btf *btf;
	if (argc != 2) return 2;
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf)) return 1;
	for (unsigned int id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		if (type && btf_is_func(type))
			puts(btf__name_by_offset(btf, type->name_off));
	}
	btf__free(btf);
	return 0;
}
