// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
// Source BTF lookup for compiler analyses. This creates no runtime binding.
#include "../../kernel/include/linux/btf_context.h"
#include "../../kernel/kernel/ebpfos/function_layout.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/StringRef.h"
#include <map>
#include <set>
#include <string>
#include <tuple>
#include <vector>
namespace ebpfos {
// A C ellipsis is an unnamed trailing BTF type-zero parameter. It carries no
// physical argument and supplies no type or extent for anonymous values.
inline bool functionParameters(const btf_type *prototype,unsigned &fixed,bool &variadic) {
  return cell_function_parameters(prototype,&fixed,&variadic);
}
struct BTF {
  struct btf *data = nullptr;
  std::string error;
  // (kind, name) -> type IDs in ascending order, built on the first find().
  // Names point into the parsed BTF's string section.
  mutable llvm::DenseMap<std::pair<unsigned, llvm::StringRef>, llvm::SmallVector<unsigned, 1>> index;
  mutable bool indexed = false;
  std::set<std::pair<unsigned,int32_t>> storageTags;
  std::map<unsigned,std::set<std::tuple<bool,int32_t,std::string>>> storageDeclTags;
  // Declaration tag IDs by annotated type, ascending: the tags an all-type
  // scan for one target visits, in the same order.
  std::map<unsigned,std::vector<unsigned>> declTagIds;
  explicit BTF(const char *path) {
    data = btf__parse(path, nullptr);
    long err = libbpf_get_error(data);
    if (err) {
      data = nullptr;
      error = "cannot parse source BTF: " + std::to_string(err);
      return;
    }
    for (unsigned id = 1; id < btf__type_cnt(data); ++id) {
      if(btf_is_decl_tag(type(id))) {
        declTagIds[type(id)->type].push_back(id);
        storageTags.insert({type(id)->type,btf_decl_tag(type(id))->component_idx});
        storageDeclTags[type(id)->type].insert({bool(btf_kflag(type(id))),
            btf_decl_tag(type(id))->component_idx,name(id)});
      }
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
  // Anonymous record members expose their fields in the containing C record.
  // Named nested records and pointer targets do not expose such members.
  bool hasMember(unsigned id, llvm::StringRef spelling) const {
    std::vector<unsigned> pending{id};std::set<unsigned> seen;
    while(!pending.empty()) {
      unsigned next=strip(pending.back());pending.pop_back();
      if(!next || !seen.insert(next).second)continue;
      auto *record=type(next);
      if(!record || (!btf_is_struct(record) && !btf_is_union(record)))continue;
      for(unsigned i=0;i<btf_vlen(record);++i) {
        const auto &member=btf_members(record)[i];
        llvm::StringRef name=btf__name_by_offset(data,member.name_off);
        if(name==spelling)return true;
        if(name.empty())pending.push_back(member.type);
      }
    }
    return false;
  }
  // Exact duplicate native graphs preserve nominal names and every layout,
  // qualifier and declaration annotation; IDs and parameter names may differ.
  bool sameGraph(unsigned a,unsigned b,
                   std::set<std::pair<unsigned,unsigned>> &seen) const {
    if(a==b)return true;
    if(!a || !b)return false;
    auto *x=type(a),*y=type(b);
    if(!x || !y || btf_kind(x)!=btf_kind(y) || btf_vlen(x)!=btf_vlen(y) ||
        btf_kflag(x)!=btf_kflag(y) || name(a)!=name(b))return false;
    auto left=storageDeclTags.find(a),right=storageDeclTags.find(b);
    if((left==storageDeclTags.end())!=(right==storageDeclTags.end()) ||
        (left!=storageDeclTags.end() && left->second!=right->second))return false;
    if(!seen.insert({a,b}).second)return true;
    if(btf_is_struct(x) || btf_is_union(x)) {
      if(x->size!=y->size)return false;
      for(unsigned i=0;i<btf_vlen(x);++i) {
        auto p=btf_members(x)[i],q=btf_members(y)[i];
        if(p.offset!=q.offset || llvm::StringRef(btf__name_by_offset(data,p.name_off))!=
            btf__name_by_offset(data,q.name_off) || !sameGraph(p.type,q.type,seen))return false;
      }
      return true;
    }
    if(btf_is_array(x)) {
      auto *p=btf_array(x),*q=btf_array(y);
      return p->nelems==q->nelems && sameGraph(p->type,q->type,seen) &&
          sameGraph(p->index_type,q->index_type,seen);
    }
    if(btf_is_ptr(x) || btf_is_typedef(x) || btf_is_const(x) || btf_is_volatile(x) ||
        btf_is_restrict(x) || btf_is_type_tag(x))return sameGraph(x->type,y->type,seen);
    if(btf_is_int(x))return x->size==y->size && btf_int_encoding(x)==btf_int_encoding(y) &&
        btf_int_offset(x)==btf_int_offset(y) && btf_int_bits(x)==btf_int_bits(y);
    if(btf_is_func_proto(x)) {
      if(!sameGraph(x->type,y->type,seen))return false;
      for(unsigned i=0;i<btf_vlen(x);++i)
        if(!sameGraph(btf_params(x)[i].type,btf_params(y)[i].type,seen))return false;
      return true;
    }
    if(btf_is_enum(x) || btf_is_enum64(x)) {
      if(x->size!=y->size)return false;
      for(unsigned i=0;i<btf_vlen(x);++i) {
        unsigned p=btf_is_enum(x)?btf_enum(x)[i].name_off:btf_enum64(x)[i].name_off;
        unsigned q=btf_is_enum(y)?btf_enum(y)[i].name_off:btf_enum64(y)[i].name_off;
        uint64_t v=btf_is_enum(x)?uint32_t(btf_enum(x)[i].val):
            uint64_t(btf_enum64(x)[i].val_hi32)<<32 | btf_enum64(x)[i].val_lo32;
        uint64_t w=btf_is_enum(y)?uint32_t(btf_enum(y)[i].val):
            uint64_t(btf_enum64(y)[i].val_hi32)<<32 | btf_enum64(y)[i].val_lo32;
        if(v!=w || llvm::StringRef(btf__name_by_offset(data,p))!=
            btf__name_by_offset(data,q))return false;
      }
      return true;
    }
    if(btf_is_float(x))return x->size==y->size;
    if(btf_is_fwd(x))return true;
    // Other distinct nodes require existing exact native equivalence.
    return false;
  }
  // Scalar storage may have union alternatives, but none may contain a
  // pointer representation. Shared by physical layout and write-span checks.
  bool scalarStorage(unsigned id,std::set<unsigned> &active) const {
    id=strip(id);
    if(!id || !active.insert(id).second)return false;
    auto *record=type(id);bool result=false;
    if(record) {
      if(btf_is_int(record) || btf_is_enum(record) || btf_is_enum64(record))result=true;
      else if(btf_is_array(record))result=scalarStorage(btf_array(record)->type,active);
      else if(btf_is_struct(record) || btf_is_union(record)) {
        result=true;
        for(unsigned i=0;i<btf_vlen(record) && result;++i)
          result=scalarStorage(btf_members(record)[i].type,active);
      }
    }
    active.erase(id);return result;
  }
  // cell_abi_type_alignment(data,id), reading each visited type's
  // declaration tags from declTagIds instead of scanning every BTF type.
  unsigned abiTypeAlignment(unsigned id) const {
    for (unsigned depth = 0; depth < 64; ++depth) {
      auto *record = type(id);
      unsigned alignment = 0;
      if (!record) return ~0U;
      if (auto tags = declTagIds.find(id); tags != declTagIds.end())
        for (unsigned tag : tags->second) {
          unsigned next = cell_abi_decl_alignment(data, type(tag));
          if (!next) continue;
          if (next == ~0U || (alignment && alignment != next)) return ~0U;
          alignment = next;
        }
      if (alignment) return cell_abi_record_value(data, id) ? alignment : ~0U;
      switch (btf_kind(record)) {
      case BTF_KIND_TYPEDEF: case BTF_KIND_CONST: case BTF_KIND_VOLATILE: case BTF_KIND_RESTRICT:
        id = record->type; break;
      default: return 0;
      }
    }
    return ~0U;
  }
  std::vector<unsigned> find(unsigned kind, llvm::StringRef spelling) const {
    if (!indexed) {
      indexed = true;
      if (data) {
        index.reserve(btf__type_cnt(data));
        for (unsigned id = 1; id < btf__type_cnt(data); ++id)
          index[{btf_kind(type(id)), btf__name_by_offset(data, type(id)->name_off)}].push_back(id);
      }
    }
    auto found = index.find({kind, spelling});
    return found == index.end() ? std::vector<unsigned>{} :
        std::vector<unsigned>(found->second.begin(), found->second.end());
  }
  // A retained BTF graph can describe one object more than once. Bind the
  // exact VAR selected by libbpf, provided it owns the sole persistent
  // allocation and every other description has the identical type/contract.
  // Additional allocations, conflicting declarations and a loader-selected
  // unallocated description remain ambiguous. This supplies storage identity,
  // never constness, pointer provenance, non-nullness or writer permission.
  std::vector<unsigned> storageVariables(llvm::StringRef spelling) const {
    auto ids=find(BTF_KIND_VAR,spelling);
    if(ids.size()<2)return ids;
    int selected=btf__find_by_name_kind(data,spelling.str().c_str(),BTF_KIND_VAR);
    if(selected<=0)return ids;
    auto *variable=type(selected);
    if(!variable || !btf_is_var(variable) ||
        (btf_var(variable)->linkage!=BTF_VAR_STATIC &&
         btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED))return ids;
    for(unsigned id:ids) {
      auto *other=type(id);
      auto a=storageDeclTags.find(selected),b=storageDeclTags.find(id);
      if(other->info!=variable->info || btf_var(other)->linkage!=btf_var(variable)->linkage ||
          (a==storageDeclTags.end())!=(b==storageDeclTags.end()) ||
          (a!=storageDeclTags.end() && a->second!=b->second))return ids;
      std::set<std::pair<unsigned,unsigned>> graph;
      if(!sameGraph(variable->type,other->type,graph))return ids;
    }
    unsigned allocations=0;
    for(unsigned id=1;id<btf__type_cnt(data);++id) {
      auto *section=type(id);if(!btf_is_datasec(section))continue;
      for(unsigned i=0;i<btf_vlen(section);++i) {
        auto cell=btf_var_secinfos(section)[i];
        bool describes=false;
        for(unsigned candidate:ids)describes|=cell.type==candidate;
        if(!describes)continue;
        llvm::StringRef area=btf__name_by_offset(data,section->name_off);
        auto bytes=btf__resolve_size(data,variable->type);
        if(++allocations!=1 || cell.type!=unsigned(selected) ||
            area.starts_with(".init") || area.starts_with(".exit") ||
            area.starts_with(".tdata") || area.starts_with(".tbss") || area.contains("percpu") ||
            bytes<=0 || uint64_t(bytes)!=cell.size || cell.offset>section->size ||
            cell.size>section->size-cell.offset)return ids;
      }
    }
    return allocations==1 ? std::vector<unsigned>{unsigned(selected)} : ids;
  }
};
}
