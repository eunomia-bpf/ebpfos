// SPDX-License-Identifier: GPL-2.0-only
// Report named aggregate availability in one same-image BTF read.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
	struct btf *btf;

	if (argc < 3)
		return 2;
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 3;
	puts("name\tstatus\tconcrete_count\tforward_count\ttype_id\tsize");
	for (int arg = 2; arg < argc; arg++) {
		unsigned concrete = 0, forward = 0, id = 0, size = 0;

		for (__u32 candidate = 1; candidate < btf__type_cnt(btf); candidate++) {
			const struct btf_type *type = btf__type_by_id(btf, candidate);
			const char *name;

			if (!type)
				continue;
			if (btf_kind(type) != BTF_KIND_STRUCT &&
			    btf_kind(type) != BTF_KIND_UNION &&
			    btf_kind(type) != BTF_KIND_FWD)
				continue;
			name = btf__name_by_offset(btf, type->name_off);
			if (!name || strcmp(name, argv[arg]))
				continue;
			if (btf_kind(type) == BTF_KIND_FWD)
				forward++;
			else {
				concrete++;
				id = candidate;
				size = type->size;
			}
		}
		printf("%s\t%s\t%u\t%u\t%u\t%u\n", argv[arg],
		       concrete == 1 ? "unique_full" :
		       concrete > 1 ? "ambiguous_full" :
		       forward ? "forward_only" : "missing",
		       concrete, forward, concrete == 1 ? id : 0,
		       concrete == 1 ? size : 0);
	}
	btf__free(btf);
	return 0;
}
