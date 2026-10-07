// SPDX-License-Identifier: GPL-2.0-only
// Measurement only: inspect emitted prototypes through libbpf's C API.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  struct btf *btf = btf__parse_elf(argv[1], NULL);
  if (!btf || libbpf_get_error(btf)) return 1;
  for (__u32 id = 1; id < btf__type_cnt(btf); ++id) {
    const struct btf_type *fn = btf__type_by_id(btf, id);
    if (!btf_is_func(fn)) continue;
    const struct btf_type *proto = btf__type_by_id(btf, fn->type);
    if (!proto || !btf_is_func_proto(proto)) return 1;
    printf("FUNCTION %s linkage=%u return_type=%u params=%u\n",
           btf__name_by_offset(btf, fn->name_off), btf_vlen(fn),
           proto->type, btf_vlen(proto));
    for (unsigned i = 0; i < btf_vlen(proto); ++i) {
      const struct btf_param *param = &btf_params(proto)[i];
      printf("PARAM %u name=%s type=%u\n", i,
             btf__name_by_offset(btf, param->name_off), param->type);
    }
  }
  btf__free(btf);
  return 0;
}
