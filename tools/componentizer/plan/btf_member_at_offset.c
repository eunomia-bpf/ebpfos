// SPDX-License-Identifier: GPL-2.0-only
// Report same-size BTF struct members at an LLVM GEP byte offset.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void report_members(const struct btf *btf, const struct btf_type *type,
			   unsigned root_id, const char *root_name,
			   unsigned root_size, unsigned root_offset,
			   unsigned variants, unsigned local_bit_offset,
			   unsigned depth)
{
	for (int idx = 0; idx < btf_vlen(type); idx++) {
		const struct btf_member *member = btf_members(type) + idx;
		const struct btf_type *value, *pointee;
		const char *name, *pointee_name = "";
		int value_id, pointee_id;
		unsigned kind = 0;

		if (btf_member_bit_offset(type, idx) != local_bit_offset)
			continue;
		name = btf__name_by_offset(btf, member->name_off);
		value_id = btf__resolve_type(btf, member->type);
		value = value_id > 0 ? btf__type_by_id(btf, value_id) : NULL;
		if (!value)
			continue;
		if ((!name || !*name) && depth < 3 &&
		    (btf_kind(value) == BTF_KIND_STRUCT || btf_kind(value) == BTF_KIND_UNION)) {
			report_members(btf, value, root_id, root_name, root_size,
				       root_offset, variants, 0, depth + 1);
			continue;
		}
		if (btf_kind(value) == BTF_KIND_PTR) {
			pointee_id = btf__resolve_type(btf, value->type);
			pointee = pointee_id > 0 ? btf__type_by_id(btf, pointee_id) : NULL;
			if (pointee) {
				kind = btf_kind(pointee);
				pointee_name = btf__name_by_offset(btf, pointee->name_off);
			}
		}
		printf("%s\t%u\t%u\t%u\t%u\t%s\t%u\t%u\t%s\n",
		       root_name, root_size, root_offset, variants, root_id,
		       name ? name : "", member->type, kind,
		       pointee_name ? pointee_name : "");
	}
}

int main(int argc, char **argv)
{
	struct btf *btf;
	unsigned size, offset, variants = 0;

	if (argc != 5)
		return 2;
	size = strtoul(argv[3], NULL, 10);
	offset = strtoul(argv[4], NULL, 10);
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 3;
	puts("struct\tsize\toffset_bytes\tstruct_variants\tstruct_id\tmember\tmember_type_id\tpointee_kind\tpointee_name");
	for (__u32 id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		const char *name;

		if (!type || btf_kind(type) != BTF_KIND_STRUCT || type->size != size)
			continue;
		name = btf__name_by_offset(btf, type->name_off);
		if (name && !strcmp(name, argv[2]))
			variants++;
	}
	for (__u32 id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		const char *name;

		if (!type || btf_kind(type) != BTF_KIND_STRUCT || type->size != size)
			continue;
		name = btf__name_by_offset(btf, type->name_off);
		if (!name || strcmp(name, argv[2]))
			continue;
		report_members(btf, type, id, name, size, offset,
			       variants, offset * 8, 0);
	}
	btf__free(btf);
	return 0;
}
