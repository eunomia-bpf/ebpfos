// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
#include <tuple>

namespace ebpfos {
// Build metadata is evidence and a requested store obligation, never a read
// capability. A consumer must check initialization, every writer (including
// bulk/assembly effects), publication and replacement before promoting reads.
// Lower source numbers take precedence for the same exact field/property.
class GeneratedFieldHints {
  struct Hint {
    unsigned source;
    uint64_t writes, unknown;
    bool closed;
    std::string evidence;
  };
  using Key=std::tuple<unsigned,uint64_t,std::string>;
  std::map<Key,Hint> hints;
public:
  void add(unsigned root,uint64_t offset,std::string property,unsigned source,
      uint64_t writes,uint64_t unknown,bool closed,std::string evidence) {
    Key key{root,offset,std::move(property)};
    auto found=hints.find(key);
    if(found==hints.end() || source<found->second.source)
      hints.insert_or_assign(std::move(key),Hint{source,writes,unknown,closed,std::move(evidence)});
  }
  // Harvest exact type tags retained from Linux. No unqualified view replaces
  // an RCU/per-CPU pointer, and no tag grants a lifetime or CPU instance.
  void annotations(const BTF &image,unsigned root,uint64_t offset,unsigned type,
      uint64_t writes=0,uint64_t unknown=0) {
    std::set<unsigned> seen;
    unsigned pointers=0;
    while(type && seen.insert(type).second) {
      auto *node=image.type(type);
      if(!node)return;
      if(btf_is_type_tag(node)) {
        auto name=image.name(type);
        if(name=="percpu" || name=="__percpu")
          add(root,offset,"percpu",2,writes,unknown,false,"linux_type_tag");
        else if(name=="rcu" || name=="__rcu")
          add(root,offset,"rcu",2,writes,unknown,false,"linux_type_tag");
        else if(name=="nonnull")
          add(root,offset,"nonnull",3,writes,unknown,false,"image_store_obligation");
        type=node->type;
      } else if(btf_is_array(node)) {
        // Every element shares this declaring field's qualifier obligation.
        // Arrays reached through a pointer belong to its pointee instead;
        // do not flatten their element qualifiers onto the outer pointer.
        // The element count supplies no extent or initialized-phase proof.
        if(pointers)return;
        type=btf_array(node)->type;
      } else if(btf_is_ptr(node)) {
        // A qualifier on a pointer cell's own pointee is a different field
        // contract from one two or more indirections away. Do not flatten it.
        if(++pointers>1)return;
        type=node->type;
      } else if(btf_is_typedef(node) || btf_is_const(node) ||
          btf_is_volatile(node) || btf_is_restrict(node))type=node->type;
      else return;
    }
  }
  void write(llvm::raw_ostream &out,const BTF &image) const {
    uint64_t counts[3]={};
    out<<"btf_id\ttype\tfield\toffset\tproperty\tsource\twrites\tunknown_writers\twriter_graph_closed\tread_promotion\tevidence\tobligation\n";
    for(const auto &[key,hint]:hints) {
      auto [root,offset,property]=key;++counts[hint.source-1];
      std::string field;
      const auto *record=image.type(root);
      if(record && btf_is_struct(record))
        for(unsigned i=0;i<btf_vlen(record);++i)
          if(btf_member_bit_offset(record,i)/8==offset) {
            auto &member=btf_members(record)[i];
            // Zero-length padding can share an offset with the real field.
            // Prefer the member with storage; retain a flexible member's
            // name when no later member occupies this offset.
            if(field.empty())field=btf__name_by_offset(image.data,member.name_off);
            if(btf__resolve_size(image.data,member.type)>0) {
              field=btf__name_by_offset(image.data,member.name_off);break;
            }
          }
      out<<root<<'\t'<<image.name(root)<<'\t'<<field<<'\t'<<offset<<'\t'<<property<<'\t'
         <<hint.source<<'\t'<<hint.writes<<'\t'<<hint.unknown<<'\t'<<hint.closed
         <<"\t0\t"<<hint.evidence<<"\tcheck_initialization_all_writers_publication_and_replacement\n";
    }
    llvm::outs()<<"GENERATED_FIELD_HINTS inference="<<counts[0]<<" linux_source="<<counts[1]
        <<" proposals="<<counts[2]<<" read_promotions=0\n";
  }
};
} // namespace ebpfos
