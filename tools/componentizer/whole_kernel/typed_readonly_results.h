// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "null_results.h"
#include "llvm/Analysis/ValueTracking.h"

namespace ebpfos {
// Describe complete core records without erasing their pointer fields. NULL is
// allowed; every non-NULL exit must prove the exact core BTF type and lifetime.
// The description changes no instruction and supplies no assumed provenance.
inline unsigned describeTypedReadonlyResults(llvm::Module &module) {
  using namespace llvm;
  auto plain=[](DIType *type) {
    while(auto *part=dyn_cast_or_null<DIDerivedType>(type)) {
      unsigned tag=part->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=part->getBaseType();
    }
    return type;
  };
  auto hasTag=[](const Function &function) {
    auto *scope=function.getSubprogram();
    auto *annotations=scope ? dyn_cast_or_null<MDNode>(scope->getRawAnnotations()):nullptr;
    if(annotations)for(const auto &operand:annotations->operands()) {
      auto *pair=dyn_cast_or_null<MDNode>(operand.get());
      auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(0)):nullptr;
      auto *value=kind ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
      if(kind && kind->getString()=="btf_decl_tag" && value &&
          (value->getString()=="ret:ro_kernel_btf" || value->getString()=="ret:null"))return true;
    }
    return false;
  };
  unsigned changed=0;bool progress;
  do {
    progress=false;
    for(Function &function:module) {
      auto *scope=function.getSubprogram();
      if(function.isDeclaration() || function.hasLocalLinkage() || !scope || !scope->getType() ||
          !function.getReturnType()->isPointerTy() || function.getReturnType()->getPointerAddressSpace())continue;
      auto types=scope->getType()->getTypeArray();
      auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(types.size() ? dyn_cast_or_null<DIType>(types[0]):nullptr));
      if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getDWARFAddressSpace() ||
          pointer->getSizeInBits()!=module.getDataLayout().getPointerSizeInBits(0))continue;
      auto *record=dyn_cast_or_null<DICompositeType>(plain(pointer->getBaseType()));
      if(!record || record->getTag()!=dwarf::DW_TAG_structure_type ||
          record->getName().empty() || !record->getSizeInBits())continue;
      bool described=false;SmallVector<Metadata *,4> tags;
      if(auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations()))
        for(const auto &operand:annotations->operands()) {
          tags.push_back(operand.get());
          auto *pair=dyn_cast_or_null<MDNode>(operand.get());
          auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(0)):nullptr;
          auto *value=kind ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
          described|=kind && kind->getString()=="btf_decl_tag" && value && value->getString().starts_with("ret:");
        }
      if(described)continue;
      SmallPtrSet<Value *,16> active;
      auto stable=[&](auto &&self,Value *value)->bool {
        if(isa<ConstantPointerNull>(value))return true;
        if(!active.insert(value).second)return false;
        auto pop=make_scope_exit([&]{active.erase(value);});
        int64_t offset=0;
        Value *base=GetPointerBaseWithConstantOffset(value,offset,module.getDataLayout());
        if(offset)return false;
        if(auto *global=dyn_cast<GlobalVariable>(base))
          return global->getSection()==".ksyms" && global->isConstant() && !global->isThreadLocal() &&
            !global->getAddressSpace() && isa<StructType>(global->getValueType()) && global->getValueType()->isSized();
        if(auto *call=dyn_cast<CallBase>(base)) {
          auto *callee=call->getCalledFunction();
          return callee && !callee->isDeclaration() && !call->hasOperandBundles() && hasTag(*callee);
        }
        if(auto *phi=dyn_cast<PHINode>(base)) {
          if(!phi->getNumIncomingValues())return false;
          for(Value *incoming:phi->incoming_values())if(!self(self,incoming))return false;
          return true;
        }
        if(auto *select=dyn_cast<SelectInst>(base))
          return self(self,select->getTrueValue()) && self(self,select->getFalseValue());
        return false;
      };
      bool valid=true,returned=false;
      for(Instruction &instruction:instructions(function))if(auto *ret=dyn_cast<ReturnInst>(&instruction)) {
        returned=true;
        if(!stable(stable,ret->getReturnValue())){valid=false;break;}
      }
      if(!valid || !returned)continue;
      tags.push_back(MDTuple::get(module.getContext(),{MDString::get(module.getContext(),"btf_decl_tag"),
          MDString::get(module.getContext(),"ret:ro_kernel_btf")}));
      auto *next=DISubprogram::getDistinct(module.getContext(),scope->getScope(),scope->getName(),
          scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),
          scope->getContainingType(),scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),
          scope->getSPFlags(),scope->getUnit(),scope->getTemplateParams(),scope->getDeclaration(),nullptr,
          scope->getThrownTypes(),MDTuple::get(module.getContext(),tags),scope->getTargetFuncName());
      rebaseDebugSubprogram(function,next);++changed;progress=true;
    }
  } while(progress);
  return changed;
}
} // namespace ebpfos
