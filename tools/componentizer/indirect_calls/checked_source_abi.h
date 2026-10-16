// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_register_types.h"
#include "llvm/TargetParser/Triple.h"
namespace ebpfos {
// The source C prototype stays intact in the target witness. Model only an
// exact SysV pair of full-width fields when Clang expands a value argument.
// Both fields must fit the six native integer argument registers together;
// the SysV rollback-to-memory case is not a flat register interface.
// A pointer field remains a physical pointer, never scalar packet contents.
struct CheckedSourceABI {
  struct Slot {unsigned parameter,type,member;};
  const BTF &btf;
  SmallVector<Slot,8> slots;
  bool valid=false,expanded=false;
  CheckedSourceABI(const BTF &btf,FunctionType *physical,unsigned prototype,StringRef triple):btf(btf) {
    auto *p=btf.type(prototype);
    if(!p || !btf_is_func_proto(p) || physical->isVarArg() ||
       !checkedRegisterType(btf,physical->getReturnType(),p->type))return;
    unsigned at=0;
    for(unsigned i=0;i<btf_vlen(p);++i) {
      unsigned id=btf_params(p)[i].type;
      if(!id || at>=physical->getNumParams())return;
      if(checkedRegisterType(btf,physical->getParamType(at),id)) {
        slots.push_back({i,id,~0U});++at;continue;
      }
      auto record=btf.strip(id,false);auto *t=btf.type(record);
      unsigned alias=id;std::set<unsigned> aliases;
      while(alias!=record && aliases.insert(alias).second) {
        if(btf.storageDeclTags.count(alias))return;
        auto *type=btf.type(alias);if(!type)return;alias=type->type;
      }
      if(alias!=record)return;
      StringRef name=btf__name_by_offset(btf.data,btf_params(p)[i].name_off);
      if(Triple(triple).getArch()!=Triple::x86_64 || !Triple(triple).isOSLinux() || btf__pointer_size(btf.data)!=8 ||
         !t || !btf_is_struct(t) || t->size!=16 || btf_vlen(t)!=2 || name.contains("__") ||
         btf.storageDeclTags.count(record) || at+2>physical->getNumParams() || at+2>6)return;
      for(unsigned field=0;field<2;++field) {
        unsigned member=btf_members(t)[field].type;auto *type=btf.type(btf.strip(member));
        if(btf_member_bitfield_size(t,field) || btf_member_bit_offset(t,field)!=field*64 ||
           !type || (btf_is_int(type) && (btf_int_bits(type)!=64 || btf_int_offset(type))) ||
           (!btf_is_ptr(type) && !((btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) && type->size==8)) ||
           !checkedRegisterType(btf,physical->getParamType(at),member))return;
        slots.push_back({i,member,field});++at;
      }
      expanded=true;
    }
    valid=at==physical->getNumParams();
  }
  std::string name(unsigned prototype,unsigned physical) const {
    auto slot=slots[physical];
    if(slot.member!=~0U)return "argument"+std::to_string(slot.parameter)+"field"+std::to_string(slot.member);
    return btf__name_by_offset(btf.data,btf_params(btf.type(prototype))[slot.parameter].name_off);
  }
  DIType *description(DISubroutineType *signature,unsigned physical) const {
    auto slot=slots[physical];auto types=signature->getTypeArray();
    if(slot.parameter+1>=types.size())return nullptr;
    auto *type=dyn_cast_or_null<DIType>(types[slot.parameter+1]);
    if(slot.member==~0U)return type;
    while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
      auto tag=alias->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
         tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return nullptr;
      type=alias->getBaseType();
    }
    auto *record=dyn_cast_or_null<DICompositeType>(type);if(!record)return nullptr;
    for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
      if(member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember() && !member->isBitField() &&
         member->getOffsetInBits()==slot.member*64 && member->getSizeInBits()==64)return member->getBaseType();
    return nullptr;
  }
  DISubroutineType *signature(DISubroutineType *original,DIBuilder &debug) const {
    if(!valid)return nullptr;
    SmallVector<Metadata *,8> types{original->getTypeArray()[0]};
    for(unsigned i=0;i<slots.size();++i) {
      auto *type=description(original,i);if(!type)return nullptr;types.push_back(type);
    }
    return debug.createSubroutineType(debug.getOrCreateTypeArray(types));
  }
};
}
