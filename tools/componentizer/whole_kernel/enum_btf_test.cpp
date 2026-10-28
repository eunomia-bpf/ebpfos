// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  auto *types = btf__parse_elf(argv[1], nullptr);
  if (libbpf_get_error(types)) return 3;
  struct Expected { const char *name; unsigned kind, size, values; };
  Expected expected[] = {{"pending", BTF_KIND_ENUM, 4, 0},
                         {"compact", BTF_KIND_ENUM, 1, 1},
                         {"wide", BTF_KIND_ENUM64, 8, 1}};
  for (auto entry : expected) {
    int id = btf__find_by_name_kind(types, entry.name, entry.kind);
    const auto *type = id > 0 ? btf__type_by_id(types, id) : nullptr;
    if (!type || type->size != entry.size || btf_vlen(type) != entry.values)
      return 4;
  }
  btf__free(types);
}
