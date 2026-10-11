// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Source BTF lookup for compiler analyses. This creates no runtime binding.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "llvm/ADT/StringRef.h"
#include <map>
#include <set>
#include <string>
#include <vector>
namespace ebpfos {
struct BTF {
  struct btf *data = nullptr;
  std::string error;
  std::map<std::pair<unsigned, std::string>, std::vector<unsigned>> index;
  std::set<std::pair<unsigned,int32_t>> storageTags;
  explicit BTF(const char *path) {
    data = btf__parse(path, nullptr);
    long err = libbpf_get_error(data);
    if (err) {
      data = nullptr;
      error = "cannot parse source BTF: " + std::to_string(err);
      return;
    }
    for (unsigned id = 1; id < btf__type_cnt(data); ++id) {
      index[{btf_kind(type(id)), name(id)}].push_back(id);
      if(btf_is_decl_tag(type(id)))
        storageTags.insert({type(id)->type,btf_decl_tag(type(id))->component_idx});
    }
  }
  BTF(const BTF &) = delete;
  BTF &operator=(const BTF &) = delete;
  ~BTF() { btf__free(data); }
  const btf_type *type(unsigned id) const { return btf__type_by_id(data, id); }
  std::string name(unsigned id) const {
    auto *record = type(id);
    return record ? btf__name_by_offset(data, record->name_off) : "";
  }
  unsigned strip(unsigned id, bool tags = true) const {
    std::set<unsigned> seen;
    while (id && seen.insert(id).second) {
      auto *record = type(id);
      if (!record) return 0;
      unsigned kind = btf_kind(record);
      if (kind != BTF_KIND_TYPEDEF && kind != BTF_KIND_CONST &&
          kind != BTF_KIND_VOLATILE && kind != BTF_KIND_RESTRICT &&
          (!tags || kind != BTF_KIND_TYPE_TAG)) break;
      id = record->type;
    }
    return id;
  }
  std::vector<unsigned> find(unsigned kind, llvm::StringRef spelling) const {
    auto found = index.find({kind, spelling.str()});
    return found == index.end() ? std::vector<unsigned>{} : found->second;
  }
};
}
