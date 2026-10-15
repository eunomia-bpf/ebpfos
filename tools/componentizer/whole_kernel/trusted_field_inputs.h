// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <optional>
#include <queue>
namespace ebpfos {
struct TrustedInputField { unsigned offset; bool nullable; bool embedded=false; };
// One ordinary field of the real producer. This does not promise trust or
// non-nullness: the load retains its verifier type and the global call must
// accept that actual value. Qualified pointers need their own producer scope.
inline std::optional<unsigned> ordinaryInputFieldOffset(BTF &image,unsigned start,unsigned target) {
  auto *record=image.type(start);std::optional<unsigned> found;
  if(!record || !btf_is_struct(record))return {};
  for(unsigned n=0;n<btf_vlen(record);++n) {
    auto member=btf_members(record)[n];unsigned id=member.type;
    while(id && btf_is_typedef(image.type(id)))id=image.type(id)->type;
    auto *pointer=image.type(id);
    if(!pointer || !btf_is_ptr(pointer))continue;
    id=pointer->type;
    while(id && btf_is_typedef(image.type(id)))id=image.type(id)->type;
    if(id!=target || !btf_is_struct(image.type(id)) || !image.type(id)->size)continue;
    unsigned bits=btf_member_bit_offset(record,n),bytes=btf__pointer_size(image.data);
    if(btf_member_bitfield_size(record,n) || bits%8 || bits/8>record->size ||
        !bytes || bytes>record->size-bits/8)continue;
    if(found)return {};
    found=bits/8;
  }
  return found;
}
// Embedded records remain part of the producer's allocation. Only ordinary,
// byte-aligned struct fields participate; pointer/union/array edges do not.
inline std::optional<unsigned> embeddedInputOffset(BTF &image,unsigned start,unsigned target) {
  std::queue<std::pair<unsigned,unsigned>> pending;pending.push({image.strip(start),0});
  std::set<unsigned> seen;
  while(!pending.empty()) {
    auto [id,offset]=pending.front();pending.pop();
    if(!seen.insert(id).second)continue;
    if(id==image.strip(target))return offset;
    auto *record=image.type(id);if(!record || !btf_is_struct(record))continue;
    for(unsigned i=0;i<btf_vlen(record);++i) {
      auto field=btf_members(record)[i];
      if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8)continue;
      unsigned child=field.type;
      while(child && btf_is_typedef(image.type(child)))child=image.type(child)->type;
      auto *member=image.type(child);
      if(!member || !btf_is_struct(member) || !member->size)continue;
      unsigned displacement=btf_member_bit_offset(record,i)/8;
      if(displacement>record->size || member->size>record->size-displacement ||
          offset>UINT32_MAX-displacement)continue;
      pending.push({child,offset+displacement});
    }
  }
  return std::nullopt;
}
// Discover only the stock verifier's emitted trusted-field schemas. The
// resulting loads still undergo the ordinary verifier's checks in the guest.
inline std::optional<std::vector<TrustedInputField>> trustedInputPath(
    BTF &image, unsigned start, unsigned target) {
  struct Node { unsigned type; std::vector<TrustedInputField> path; };
  auto search=[&](bool embedded)->std::optional<std::vector<TrustedInputField>> {
  std::queue<Node> pending; pending.push({image.strip(start),{}});
  std::set<unsigned> seen;
  while (!pending.empty()) {
    auto node=std::move(pending.front()); pending.pop();
    if (!seen.insert(node.type).second) continue;
    if (node.type==image.strip(target)) return node.path;
    auto *record=image.type(node.type);
    if (!record || !btf_is_struct(record)) continue;
    for (bool nullable : {false,true}) {
      auto schemas=image.find(BTF_KIND_STRUCT,image.name(node.type)+
          (nullable ? "__safe_trusted_or_null" : "__safe_trusted"));
      if (schemas.size()!=1) continue;
      auto *schema=image.type(schemas.front());
      for (unsigned i=0;i<btf_vlen(schema);++i) {
        auto proof=btf_members(schema)[i];
        auto *proofType=image.type(image.strip(proof.type));
        if (!proofType || !btf_is_ptr(proofType)) continue;
        llvm::StringRef name=btf__name_by_offset(image.data,proof.name_off);
        for (unsigned j=0;j<btf_vlen(record);++j) {
          auto field=btf_members(record)[j];
          if (name!=btf__name_by_offset(image.data,field.name_off) ||
              btf_member_bitfield_size(record,j) || btf_member_bit_offset(record,j)%8) continue;
          std::set<std::pair<unsigned,unsigned>> compared;
          if (!image.sameGraph(field.type,proof.type,compared)) continue;
          unsigned next=image.strip(proofType->type);
          auto path=node.path;
          path.push_back({btf_member_bit_offset(record,j)/8,nullable});
          pending.push({next,std::move(path)});
        }
      }
    }
    if(embedded)for(unsigned i=0;i<btf_vlen(record);++i) {
      auto field=btf_members(record)[i];
      if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8)continue;
      unsigned child=field.type;
      while(child && btf_is_typedef(image.type(child)))child=image.type(child)->type;
      auto *member=image.type(child);
      if(!member || !btf_is_struct(member) || !member->size)continue;
      unsigned offset=btf_member_bit_offset(record,i)/8;
      if(offset>record->size || member->size>record->size-offset)continue;
      auto path=node.path;path.push_back({offset,false,true});
      pending.push({child,std::move(path)});
    }
  }
  return std::nullopt;
  };
  // Preserve existing producers; compose by-value and trusted-pointer edges
  // only when the pointer-only search cannot reach the requested object.
  if(auto path=search(false))return path;
  return search(true);
}
}
