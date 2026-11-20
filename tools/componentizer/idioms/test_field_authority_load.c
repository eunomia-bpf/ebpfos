/* SPDX-License-Identifier: GPL-2.0-only */
#include "field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>

static void table(const char *path, const char *text)
{
	FILE *file = fopen(path, "w");
	assert(file);
	assert(fputs(text, file) >= 0);
	assert(!fclose(file));
}

int main(int argc, char **argv)
{
	assert(argc == 2);
	struct btf *types = btf__new_empty();
	int integer = btf__add_int(types, "int", 4, BTF_INT_SIGNED);
	int proto = btf__add_func_proto(types, integer);
	int entry = btf__add_func(types, "entry", BTF_FUNC_GLOBAL, proto);
	int other = btf__add_func(types, "other", BTF_FUNC_GLOBAL, proto);
	int writer = btf__add_func(types, "writer", BTF_FUNC_GLOBAL, proto);
	assert(writer > 0);
	struct bpf_func_info info[] = {{0, entry}, {2, other}, {4, writer}};
	struct ebpfos_field_authority *authority = NULL;
	LIBBPF_OPTS(bpf_prog_load_opts, opts, .func_info = info,
		.func_info_cnt = 3, .func_info_rec_size = sizeof(info[0]));
	table(argv[1], "function\tbtf_id\toffset\tsize\nwriter\t12\t8\t8\nabsent\t12\t0\t8\n");
	assert(!ebpfos_field_authority_open(argv[1], &authority));
	assert(!ebpfos_field_authority_prepare(types, &opts, authority));
	assert(opts.ebpfos_field_access_cnt == 1);
	const struct bpf_ebpfos_field_access *rows = opts.ebpfos_field_accesses;
	assert(rows[0].func_info_idx == 2 && rows[0].offset == 8 && rows[0].size == 8);
	assert(opts.prog_flags & BPF_F_EBPFOS_COMPONENT);
	puts("final_order_and_absent_writer,1");
	info[1].type_id = writer;
	assert(!ebpfos_field_authority_prepare(types, &opts, authority));
	puts("duplicate_final_writer_is_metadata,1");
	info[1].type_id = integer;
	assert(!ebpfos_field_authority_prepare(types, &opts, authority));
	puts("other_final_btf_does_not_refuse,1");
	ebpfos_field_authority_close(authority);
	const char *forwarded[] = {"writer 12 8 8 ignored\n", "writer -1 8 8\n",
		"writer 4294967296 8 8\n", "writer 12 4294967295 8\n",
		"writer 12 8 9\n", "writer 0 8 8\n"};
	for (unsigned i = 0; i < sizeof(forwarded)/sizeof(*forwarded); i++) {
		table(argv[1], forwarded[i]);
		assert(!ebpfos_field_authority_open(argv[1], &authority));
		/* opts is a complete allocated object despite its nominal size. */
		opts.sz = 0;
		assert(!ebpfos_field_authority_prepare(types, &opts, authority));
		assert(opts.ebpfos_field_access_cnt == 1);
		opts.sz = sizeof(opts);
		ebpfos_field_authority_close(authority);
		printf("table_metadata_%u_forwarded,1\n", i);
	}
	table(argv[1], "writer 12 8\n");
	assert(ebpfos_field_authority_open(argv[1], &authority) == -EINVAL);
	assert(!authority);
	puts("actual_numeric_parse_failure,1");
	info[1].type_id = other;
	table(argv[1], "");
	assert(!ebpfos_field_authority_open(argv[1], &authority));
	assert(!ebpfos_field_authority_prepare(types, &opts, authority));
	assert(!opts.ebpfos_field_accesses && !opts.ebpfos_field_access_cnt);
	puts("empty_table_grants_nothing,1");
	ebpfos_field_authority_close(authority);
	btf__free(types);
	return 0;
}
