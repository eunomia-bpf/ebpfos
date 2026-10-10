#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  btf *types = btf__parse_elf(argv[1], nullptr);
  if (libbpf_get_error(types)) return 3;
  puts("name,linkage,arg_count,arg0_kind,arg0_bytes,return_kind,return_bytes,pointer_arg_index,pointer_pointee_kind,pointer_pointee_name,pointer_pointee_bytes,pointer_pointee_const,pointer_pointee_volatile,pointer_decl_tags,arg1_kind,arg1_bytes,arg2_kind,arg2_bytes,arg3_kind,arg3_bytes,arg4_kind,arg4_bytes");
  for (__u32 i = 1; i < btf__type_cnt(types); ++i) {
    const auto *fn = btf__type_by_id(types, i);
    if (!btf_is_func(fn)) continue;
    const char *name = btf__name_by_offset(types, fn->name_off);
    if (strcmp(name, "inline_record") && strcmp(name, "nonnull_record") && !strstr(name, "_record") &&
        !strstr(name, "_entry") && !strstr(name, "_step") && strncmp(name, "inline_rec", 10)) continue;
    const auto *proto = btf__type_by_id(types, fn->type);
    if (!btf_is_func_proto(proto)) return 4;
    const unsigned nargs = btf_vlen(proto);
    const int arg = nargs ? btf__resolve_type(types, btf_params(proto)[0].type) : 0;
    const int arg1 = nargs > 1 ? btf__resolve_type(types, btf_params(proto)[1].type) : 0;
    if (nargs > 1 && arg1 <= 0) return 5;
    const auto *a1 = arg1 ? btf__type_by_id(types, arg1) : nullptr;
    const int arg2 = nargs > 2 ? btf__resolve_type(types, btf_params(proto)[2].type) : 0;
    if (nargs > 2 && arg2 <= 0) return 5;
    const auto *a2 = arg2 ? btf__type_by_id(types, arg2) : nullptr;
    const int arg3 = nargs > 3 ? btf__resolve_type(types, btf_params(proto)[3].type) : 0;
    if (nargs > 3 && arg3 <= 0) return 5;
    const auto *a3 = arg3 ? btf__type_by_id(types, arg3) : nullptr;
    const int arg4 = nargs > 4 ? btf__resolve_type(types, btf_params(proto)[4].type) : 0;
    if (nargs > 4 && arg4 <= 0) return 5;
    const auto *a4 = arg4 ? btf__type_by_id(types, arg4) : nullptr;
    const int ret = proto->type ? btf__resolve_type(types, proto->type) : 0;
    if ((nargs && arg <= 0) || ret < 0) return 5;
    const auto *a = nargs ? btf__type_by_id(types, arg) : nullptr;
    const auto *r = ret ? btf__type_by_id(types, ret) : nullptr;
    const int pointer_index = a && btf_is_ptr(a) ? 0 : a4 && btf_is_ptr(a4) ? 4 : -1;
    const auto *pointer = pointer_index == 0 ? a : pointer_index == 4 ? a4 : nullptr;
    unsigned pointee_kind = 0, is_const = 0, is_volatile = 0;
    const char *pointee_name = pointer && !pointer->type ? "void" : "";
    long long pointee_bytes = 0;
    if (pointer && pointer->type) {
      __u32 id = pointer->type;
      const btf_type *pointed = btf__type_by_id(types, id);
      while (pointed && btf_is_mod(pointed)) {
        is_const |= btf_is_const(pointed); is_volatile |= btf_is_volatile(pointed);
        id = pointed->type; pointed = btf__type_by_id(types, id);
      }
      const int resolved = btf__resolve_type(types, id);
      if (resolved <= 0) return 6;
      pointed = btf__type_by_id(types, resolved);
      pointee_kind = btf_kind(pointed);
      pointee_name = btf__name_by_offset(types, pointed->name_off);
      pointee_bytes = btf__resolve_size(types, resolved);
    }
    std::string tags;
    for (__u32 j = 1; j < btf__type_cnt(types); ++j) {
      const auto *tag = btf__type_by_id(types, j);
      if (btf_is_decl_tag(tag) && tag->type == i && btf_decl_tag(tag)->component_idx == pointer_index) {
        if (!tags.empty()) tags += ';';
        tags += btf__name_by_offset(types, tag->name_off);
      }
    }
    printf("%s,%u,%u,%u,%lld,%u,%lld,%d,%u,%s,%lld,%u,%u,%s,%u,%lld,%u,%lld,%u,%lld,%u,%lld\n", name, btf_vlen(fn), nargs,
           a ? btf_kind(a) : 0, a ? (long long)btf__resolve_size(types, arg) : 0,
           r ? btf_kind(r) : 0, r ? (long long)btf__resolve_size(types, ret) : 0, pointer_index, pointee_kind, pointee_name,
           pointee_bytes, is_const, is_volatile, tags.c_str(), a1 ? btf_kind(a1) : 0,
           a1 ? (long long)btf__resolve_size(types, arg1) : 0, a2 ? btf_kind(a2) : 0,
           a2 ? (long long)btf__resolve_size(types, arg2) : 0, a3 ? btf_kind(a3) : 0,
           a3 ? (long long)btf__resolve_size(types, arg3) : 0, a4 ? btf_kind(a4) : 0,
           a4 ? (long long)btf__resolve_size(types, arg4) : 0);
  }
  btf__free(types);
}
