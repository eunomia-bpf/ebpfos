// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <optional>
#include <queue>
namespace ebpfos {
struct TrustedInputField { unsigned offset; bool nullable; };
// Discover only the stock verifier's emitted trusted-field schemas. The
// resulting loads still undergo the ordinary verifier's checks in the guest.
inline std::optional<std::vector<TrustedInputField>> trustedInputPath(
    BTF &image, unsigned start, unsigned target) {
  struct Node { unsigned type; std::vector<TrustedInputField> path; };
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
  }
  return std::nullopt;
}
}
