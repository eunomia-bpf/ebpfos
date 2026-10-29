// SPDX-License-Identifier: GPL-2.0-only
/* Enumerate actual native BTF call targets for census source resolution. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdio.h>
int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 struct btf *types = btf__parse(argv[1], NULL);
 if (libbpf_get_error(types)) return 2;
 for (unsigned id = 1; id < btf__type_cnt(types); id++) {
  const struct btf_type *type = btf__type_by_id(types, id);
  if (btf_kind(type) == BTF_KIND_FUNC)
   puts(btf__name_by_offset(types, type->name_off));
 }
 btf__free(types);
 return 0;
}
