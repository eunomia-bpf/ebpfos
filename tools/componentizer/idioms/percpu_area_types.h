// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include <optional>

namespace ebpfos {
// A metadata view of the existing section, not an allocation or a stronger
// pointer contract. The stock helper checks the actual template capability.
struct CpuAreaView { unsigned variable, type, size; };
inline std::optional<CpuAreaView> cpuAreaView(const BTF &image) {
  auto vars=image.find(BTF_KIND_VAR,"__percpu_area");
  auto sections=image.find(BTF_KIND_DATASEC,".data..percpu");
  if (vars.size()!=1 || sections.size()!=1)return {};
  auto *section=image.type(sections[0]);
  auto *entry=btf_var_secinfos(section);
  unsigned id=image.strip(image.type(vars[0])->type);
  auto *type=image.type(id);
  if (btf_vlen(section)!=1 || entry->type!=vars[0] || entry->offset ||
      !type || !btf_is_struct(type) || image.name(id)!="__percpu_layout" ||
      !type->size || type->size!=section->size || entry->size!=type->size)return {};
  return CpuAreaView{vars[0],id,type->size};
}
inline std::optional<unsigned> cpuAreaOffset(const BTF &image,CpuAreaView area,
                                             llvm::StringRef name,unsigned type) {
  auto *record=image.type(area.type);
  std::optional<unsigned> result;
  for (unsigned n=0;n<btf_vlen(record);++n) {
    auto &member=btf_members(record)[n];
    if (name!=btf__name_by_offset(image.data,member.name_off))continue;
    auto bits=btf_member_bit_offset(record,n);
    auto bytes=btf__resolve_size(image.data,member.type);
    bool same=member.type==type;
    // A checked non-null store obligation changes no layout or pointee.
    // It supplies no LLVM assumption and does not promote a nullable read.
    if (!same) {
      auto *source=image.type(type),*target=image.type(member.type);
      auto *tag=target && btf_is_ptr(target) ? image.type(target->type):nullptr;
      same=source && btf_is_ptr(source) && tag && btf_is_type_tag(tag) &&
          image.name(target->type)=="nonnull" && tag->type==source->type;
    }
    if (result || btf_member_bitfield_size(record,n) || bits%8 || bytes<=0 ||
        !same || bits/8>area.size || unsigned(bytes)>area.size-bits/8)return {};
    result=bits/8;
  }
  return result;
}
}
