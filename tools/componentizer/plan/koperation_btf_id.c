// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>

int main(int argc, char **argv)
{
	struct btf *btf;
	int id;

	if (argc != 3)
		return 2;
	btf = btf__parse(argv[1], NULL);
	if (libbpf_get_error(btf))
		return 1;
	id = btf__find_by_name_kind(btf, argv[2], BTF_KIND_FUNC);
	if (id <= 0)
		return 1;
	printf("%d\n", id);
	btf__free(btf);
	return 0;
}
