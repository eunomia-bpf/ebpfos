// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "writable_scalar_arguments.h"

namespace ebpfos {
// A source declaration can name a storage layout without providing an ABI or
// an address capability. Share the exact record match for formals and returns.
inline unsigned sourceRecordPointerStorage(DIType *source,ImageTypes &types,
                                          bool layoutOnly=false) {
  auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      !pointer->getAnnotations().empty() ||
      pointer->getDWARFAddressSpace() ||
      pointer->getSizeInBits()!=types.layout.getPointerSizeInBits(0))return 0;
  DIType *pointee=pointer->getBaseType();
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(pointee)) {
    unsigned tag=alias->getTag();
    // An actual source store can cast away C qualifiers (for example
    // get_cred's reference bookkeeping). They do not change its coordinates.
    // Retain qualifiers for every capability/return consumer; layout-only
    // evidence still supplies no writable pointer or argument contract.
    bool ordinary=tag==dwarf::DW_TAG_typedef || (layoutOnly &&
        (tag==dwarf::DW_TAG_const_type || tag==dwarf::DW_TAG_volatile_type ||
         tag==dwarf::DW_TAG_restrict_type));
    if(!ordinary || !alias->getAnnotations().empty())return 0;
    pointee=alias->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(pointee);
  if(!record || record->isForwardDecl() || !record->getSizeInBits() ||
      (layoutOnly ? ImageTypes::hasOtherTypeAnnotations(record) :
                    !record->getAnnotations().empty()) ||
      record->getTag()!=dwarf::DW_TAG_structure_type)return 0;
  unsigned result=0;
  for(unsigned id:types.image.find(BTF_KIND_STRUCT,record->getName())) {
    if(types.declarationTags.count(id) || !objectParameterLayout(types,id,record))continue;
    if(result)return 0;
    result=id;
  }
  return result;
}

// A private or optimized function need not retain a native FUNC prototype.
// Its own physical formal and complete source record can still identify the
// destination of a source write. This is layout only, not a callable ABI or
// proof that an incoming pointer is non-null, trusted or live.
inline unsigned sourceArgumentStorage(Argument &argument,ImageTypes &types,
                                      bool layoutOnly=false) {
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
      argument.hasPreallocatedAttr())return 0;
  DIType *source=scalarArgumentSource(argument);
  if(!source && layoutOnly) {
    // Retain widths across already-emitted interfaces too. Read the current
    // physical description; parameter tags supply no layout or pointer fact.
    auto *scope=argument.getParent()->getSubprogram();
    auto *signature=scope ? scope->getType():nullptr;
    if(!signature || signature->getTypeArray().size()!=argument.getParent()->arg_size()+1)return 0;
    source=dyn_cast_or_null<DIType>(signature->getTypeArray()[argument.getArgNo()+1]);
    bool seen=false,valid=true;
    auto inspect=[&](DILocalVariable *variable) {
      if(variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)return;
      seen=true;valid &= variable->getType()==source;
    };
    for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
    for(Instruction &instruction:instructions(argument.getParent())) {
      if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(debug->getVariable());
      for(DPValue &debug:instruction.getDbgValueRange())inspect(debug.getVariable());
    }
    if(!seen || !valid)return 0;
  }
  return sourceRecordPointerStorage(source,types,layoutOnly);
}

inline unsigned sourceReturnStorage(Function &function,ImageTypes &types,bool layoutOnly=false) {
  auto *scope=function.getSubprogram();
  auto *signature=scope ? scope->getType():nullptr;
  if(function.isVarArg() || !function.getReturnType()->isPointerTy() ||
      function.getReturnType()->getPointerAddressSpace() || !signature ||
      signature->getTypeArray().size()!=function.arg_size()+1)return 0;
  return sourceRecordPointerStorage(
      dyn_cast_or_null<DIType>(signature->getTypeArray()[0]),types,layoutOnly);
}
} // namespace ebpfos
