// SPDX-License-Identifier: GPL-2.0-only
/* Bind compiler KOperation names and declared payload ID fields to image BTF. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

static void emit_binding(struct btf *types, unsigned old, const char *symbol)
{
  uint64_t shifts = 0;
  int id = btf__find_by_name_kind(types, symbol, BTF_KIND_FUNC);
  if (id > 0) for (unsigned i = 1; i < btf__type_cnt(types); i++) {
   const struct btf_type *type = btf__type_by_id(types, i);
   if (btf_kind(type) != BTF_KIND_DECL_TAG || type->type != (unsigned)id ||
       btf_decl_tag(type)->component_idx != -1) continue;
   const char *name = btf__name_by_offset(types, type->name_off);
   const char prefix[] = "bpf_kop_payload_id:";
   if (strncmp(name, prefix, sizeof(prefix)-1)) continue;
   char *end;
   unsigned long shift = strtoul(name+sizeof(prefix)-1, &end, 10);
   if (*end || shift > 51) exit(1);
   shifts |= 1ULL << shift;
  }
  printf("%u,%d,%llu\n", old, id > 0 ? id : 0, (unsigned long long)shifts);
}

int main(int argc, char **argv)
{
 struct btf *types, *source = NULL;
 unsigned old;
 char operation[256], symbol[300];
 if (argc != 2 && argc != 3) return 2;
 types = btf__parse(argv[argc-1], NULL);
 if (libbpf_get_error(types)) return 2;
 puts("old_id,new_id,payload_id_shifts");
 if (argc == 3) {
  source = btf__parse(argv[1], NULL);
  if (libbpf_get_error(source)) return 2;
  for (old = 1; old < btf__type_cnt(source); old++) {
   const struct btf_type *type = btf__type_by_id(source, old);
   if (btf_kind(type) != BTF_KIND_FUNC) continue;
   const char *name = btf__name_by_offset(source, type->name_off);
   if (!strncmp(name, "bpf_ebpfos_kop_", strlen("bpf_ebpfos_kop_")))
    emit_binding(types, old, name);
  }
 } else while (scanf("%u\t%255s", &old, operation) == 2) {
  snprintf(symbol, sizeof(symbol), "bpf_ebpfos_kop_%s", operation);
  emit_binding(types, old, symbol);
 }
 btf__free(source);
 btf__free(types);
 return ferror(stdin) ? 1 : 0;
}
