#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  btf *types = btf__parse_elf(argv[1], nullptr);
  if (libbpf_get_error(types)) return 3;
  puts("name,linkage,arg_count,arg0_kind,arg0_bytes,return_kind,return_bytes");
  for (__u32 i = 1; i < btf__type_cnt(types); ++i) {
    const auto *fn = btf__type_by_id(types, i);
    if (!btf_is_func(fn)) continue;
    const char *name = btf__name_by_offset(types, fn->name_off);
    if (strcmp(name, "inline_record") && strcmp(name, "static_record") && !strstr(name, "_entry") &&
        strncmp(name, "inline_rec", 10)) continue;
    const auto *proto = btf__type_by_id(types, fn->type);
    if (!btf_is_func_proto(proto) || !btf_vlen(proto)) return 4;
    int arg = btf__resolve_type(types, btf_params(proto)[0].type);
    int ret = btf__resolve_type(types, proto->type);
    if (arg <= 0 || ret <= 0) return 5;
    const auto *a = btf__type_by_id(types, arg);
    const auto *r = btf__type_by_id(types, ret);
    printf("%s,%u,%u,%u,%lld,%u,%lld\n", name, btf_vlen(fn),
           btf_vlen(proto), btf_kind(a), (long long)btf__resolve_size(types, arg),
           btf_kind(r), (long long)btf__resolve_size(types, ret));
  }
  btf__free(types);
}
