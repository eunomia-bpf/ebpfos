// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "readonly_results.h"
#include <array>

namespace ebpfos {
// Follow the source record's occupied x86 INTEGER words. The backend retains
// that logical record in BTF while Clang supplies one or two physical results.
inline llvm::DIType *recordResultPlain(llvm::DIType *type) {
  for(unsigned depth=0;depth<32;++depth) {
    auto *part=llvm::dyn_cast_or_null<llvm::DIDerivedType>(type);
    if(!part)return type;
    auto tag=part->getTag();
    if(tag!=llvm::dwarf::DW_TAG_typedef && tag!=llvm::dwarf::DW_TAG_const_type &&
       tag!=llvm::dwarf::DW_TAG_volatile_type && tag!=llvm::dwarf::DW_TAG_restrict_type)return type;
    type=part->getBaseType();
  }
  return nullptr;
}
inline bool recordResultWords(llvm::DIType *description,unsigned offset,
                              std::array<unsigned,2> &words,unsigned depth=0) {
  using namespace llvm;
  auto *type=recordResultPlain(description);
  if(!type || depth>32 || type->getSizeInBits()>128 || offset>128-type->getSizeInBits())return false;
  if(auto *pointer=dyn_cast<DIDerivedType>(type)) {
    if(pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getSizeInBits()!=64 ||
       pointer->getDWARFAddressSpace() || offset%64 || words[offset/64])return false;
    words[offset/64]=2;return true;
  }
  if(isa<DIBasicType>(type) || type->getTag()==dwarf::DW_TAG_enumeration_type) {
    if(!type->getSizeInBits() || type->getSizeInBits()>64)return false;
    for(unsigned word=offset/64;word<2 && word*64<offset+type->getSizeInBits();++word) {
      if(words[word]==2)return false;
      words[word]=1;
    }
    return true;
  }
  auto *record=dyn_cast<DICompositeType>(type);
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(DINode *node:record->getElements()) {
    auto *field=dyn_cast<DIDerivedType>(node);
    if(!field || field->getTag()!=dwarf::DW_TAG_member || field->isStaticMember())continue;
    if(field->isBitField() || !recordResultWords(field->getBaseType(),offset+field->getOffsetInBits(),words,depth+1))return false;
  }
  return true;
}
inline unsigned describeReadonlyRecordResults(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.hasLocalLinkage() || !scope || !scope->getType())continue;
    auto types=scope->getType()->getTypeArray();
    auto *record=types.size()?dyn_cast_or_null<DICompositeType>(recordResultPlain(dyn_cast_or_null<DIType>(types[0]))):nullptr;
    if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || !record->getSizeInBits() || record->getSizeInBits()>128)continue;
    std::array<unsigned,2> words{};
    if(!recordResultWords(record,0,words))continue;
    SmallVector<Metadata *,4> tags;
    if(auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations()))
      for(const auto &operand:annotations->operands())tags.push_back(operand.get());
    bool added=false;unsigned physical=0;
    for(unsigned word=0;word<2;++word) {
      if(!words[word])continue;
      unsigned index=physical++;
      if(words[word]!=2)continue;
      std::string prefix="ret:record-ro:"+std::to_string(word)+":";
      bool existing=false;
      for(Metadata *tag:tags) {
        auto *pair=dyn_cast_or_null<MDNode>(tag);
        auto *value=pair && pair->getNumOperands()==2?dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
        existing|=value && value->getString().starts_with(prefix);
      }
      if(existing)continue;
      bool valid=true,returned=false;uint64_t extent=UINT64_MAX;
      for(Instruction &instruction:instructions(function))if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
        returned=true;Value *value=ret->getReturnValue();
        if(!value){valid=false;break;}
        if(!value->getType()->isPointerTy())value=FindInsertedValue(value,{index});
        if(!value || !value->getType()->isPointerTy()){valid=false;break;}
        auto bytes=readonlyResultExtent(value,module.getDataLayout());
        if(!bytes){valid=false;break;}
        extent=std::min(extent,*bytes);
      }
      if(!valid || !returned || !extent || extent>UINT32_MAX)continue;
      tags.push_back(MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),prefix+std::to_string(extent))}));
      added=true;
    }
    if(!added)continue;
    auto *next=DISubprogram::getDistinct(module.getContext(),scope->getScope(),scope->getName(),
        scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),
        scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
        scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),
        scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),
        MDTuple::get(module.getContext(),tags),scope->getTargetFuncName());
    rebaseDebugSubprogram(function,next);++changed;
  }
  return changed;
}
} // namespace ebpfos
