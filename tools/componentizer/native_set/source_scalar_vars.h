// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "computed_scalar_vars.h"
#include "../btf_image_types.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"

namespace ebpfos::native_set {
// An assembly-defined scalar may have a real, sized ELF allocation and a C
// extern declaration, but no native DWARF variable location. Its declaration
// supplies scalar meaning; the ELF supplies identity/extent, never its name
// alone. A physical LLVM scalar placeholder supplies no C declaration.
// Do not infer pointer or aggregate storage from an untyped allocation.
inline std::vector<ComputedScalar> sourceScalarVariables(const char *sourcePath,
    const char *typePath,const StaticDataIdentities &allocations) {
  using namespace llvm;
  LLVMContext context;SMDiagnostic error;
  auto source=parseIRFile(sourcePath,error,context);
  if(!source) {error.print("source storage",errs());report_fatal_error("cannot read storage declarations");}
  ImageTypes types(typePath,source->getDataLayout());std::vector<ComputedScalar> result;
  for(GlobalVariable &global:source->globals()) {
    auto *physical=dyn_cast<IntegerType>(global.getValueType());
    if(!physical || !global.isDeclaration() || !global.hasExternalLinkage() ||
        global.isThreadLocal() || global.getAddressSpace() || global.isExternallyInitialized() ||
        global.hasSection() || global.hasComdat() ||
        sourceGlobalMetadata(global,"ebpfos.runtime.capture") ||
        !types.image.find(BTF_KIND_VAR,global.getName()).empty())continue;
    auto bytes=types.layout.getTypeAllocSize(physical).getFixedValue();
    if((bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8) || physical->getBitWidth()!=bytes*8)continue;
    auto allocation=allocations.externalAllocation(global.getName(),bytes);
    if(!allocation)continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceGlobalDebug(global,descriptions);
    SmallVector<DIType *,2> declarations;
    for(auto *description:descriptions) {
      auto *variable=description->getVariable();
      StringRef name=variable->getLinkageName().empty()?variable->getName():variable->getLinkageName();
      if(variable->isLocalToUnit() || name!=global.getName() ||
          description->getExpression()->getNumElements() || !variable->getAnnotations().empty()) {
        declarations.clear();break;
      }
      declarations.push_back(variable->getType());
    }
    // The existing configured-header typeof witness also preserves extern
    // types when optimization drops debug metadata on the declaration itself.
    // Its actual initializer must address this same LLVM global.
    if(descriptions.empty())for(auto &witness:source->globals()) {
      if(witness.getName()!=(Twine("__ebpfos_data_type_")+global.getName()).str() ||
          !witness.hasInitializer() || witness.getInitializer()->stripPointerCasts()!=&global)continue;
      SmallVector<DIGlobalVariableExpression *,1> info;witness.getDebugInfo(info);
      if(info.size()!=1 || info[0]->getExpression()->getNumElements() ||
          !info[0]->getVariable()->getAnnotations().empty())continue;
      auto *pointer=dyn_cast<DIDerivedType>(info[0]->getVariable()->getType());
      if(pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits()==types.layout.getPointerSizeInBits() &&
          !pointer->getDWARFAddressSpace() && pointer->getAnnotations().empty())
        declarations.push_back(pointer->getBaseType());
    }
    if(declarations.empty())continue;
    auto matches=[&](unsigned id) {
      for(auto *declaration:declarations) {
        SmallPtrSet<DIType *,8> seenTypes;
        DIType *leaf=declaration;
        while(auto *derived=dyn_cast_or_null<DIDerivedType>(leaf)) {
          unsigned tag=derived->getTag();
          if(!seenTypes.insert(leaf).second || !derived->getAnnotations().empty() ||
              (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
               tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return false;
          leaf=derived->getBaseType();
        }
        if(!isa_and_nonnull<DIBasicType>(leaf))return false;
        std::set<std::pair<unsigned,DIType *>> seen;
        if(!types.describes(id,declaration,seen,false,true))return false;
      }
      return true;
    };
    unsigned selected=0;bool ambiguous=false;
    for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
      auto *leaf=types.image.type(types.image.strip(id));
      if(!leaf || !btf_is_int(leaf) || leaf->size!=bytes ||
          btf_int_bits(leaf)!=bytes*8 || btf_int_offset(leaf))continue;
      bool contract=false;
      for(unsigned next=id;next;) {
        auto *type=types.image.type(next);contract|=types.declarationTags.count(next)!=0;
        if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type))
          next=type->type;
        else break;
      }
      if(contract || !matches(id))continue;
      if(selected && !types.equivalent(selected,id)){ambiguous=true;break;}
      if(!selected)selected=id;
    }
    if(selected && !ambiguous)result.push_back({*allocation,selected,true,false,BTF_VAR_GLOBAL_ALLOCATED});
  }
  return result;
}
} // namespace ebpfos::native_set
