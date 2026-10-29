// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DIBuilder.h"
#include "../idioms/writable_scalar_arguments.h"
#include "../idioms/image_nonnull_contracts.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"

namespace ebpfos {
inline void requireScalarContextOutputs(llvm::Function &source,
                                       llvm::ArrayRef<unsigned> selected) {
  using namespace llvm;
  if(selected.empty())return;
  auto *scope=source.getSubprogram();auto &context=source.getContext();
  auto *tags=MDTuple::get(context,{MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nonnull")})});
  SmallVector<unsigned,4> existing;
  auto observe=[&](DILocalVariable *variable) {
    if(variable->getScope()==scope && is_contained(selected,variable->getArg()) &&
        !variable->getAnnotations().empty())existing.push_back(variable->getArg());
  };
  for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))observe(variable);
  for(Instruction &instruction:instructions(source)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))observe(value->getVariable());
    for(DPValue &value:instruction.getDbgValueRange())observe(value.getVariable());
  }
  DenseMap<DILocalVariable *,DILocalVariable *> replacements;
  auto replace=[&](DILocalVariable *variable) {
    if(variable->getScope()!=scope || !is_contained(selected,variable->getArg()) ||
        !variable->getAnnotations().empty())return variable;
    auto [found,inserted]=replacements.try_emplace(variable,nullptr);
    if(inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
        variable->getFile(),variable->getLine(),variable->getType(),variable->getArg(),
        variable->getFlags(),variable->getAlignInBits(),tags);
    return found->second;
  };
  SmallVector<Metadata *,8> retained;SmallVector<unsigned,4> described;
  for(DINode *node:scope->getRetainedNodes()) {
    if(auto *variable=dyn_cast<DILocalVariable>(node)) {
      retained.push_back(replace(variable));
      if(variable->getScope()==scope)described.push_back(variable->getArg());
    } else retained.push_back(node);
  }
  for(unsigned index:selected) {
    // This is a checked BPF call requirement. It must never seed a later
    // source non-NULL inference or become an LLVM nonnull attribute.
    if(!is_contained(existing,index))
      source.getArg(index-1)->addAttr(Attribute::get(context,InferredMemoryContractAttribute));
    if(!is_contained(described,index))
      retained.push_back(DILocalVariable::get(context,scope,source.getArg(index-1)->getName(),
          scope->getFile(),scope->getLine(),cast<DIType>(scope->getType()->getTypeArray()[index]),
          index,DINode::FlagArtificial,0,tags));
  }
  scope->replaceRetainedNodes(MDTuple::get(context,retained));
  for(Instruction &instruction:instructions(source)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
    for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
  }
}
inline bool mandatoryScalarContextStore(llvm::Argument &argument,uint64_t bytes) {
  using namespace llvm;
  Function &function=*argument.getParent();DominatorTree dominance(function);
  SmallVector<ReturnInst *,8> returns;
  for(BasicBlock &block:function)
    if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
      if(dominance.isReachableFromEntry(&block))returns.push_back(ret);
  if(returns.empty())return false;
  for(Instruction &instruction:instructions(function)) {
    Value *pointer=nullptr;Type *value=nullptr;
    if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      pointer=store->getPointerOperand();value=store->getValueOperand()->getType();
    } else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
      pointer=atomic->getPointerOperand();value=atomic->getValOperand()->getType();
    }
    // A conditional compare/exchange, a read or a checked callee requirement
    // supplies no unconditional original write to the complete object.
    if(!pointer || !value->isIntegerTy(bytes*8) || pointer->getType()->getPointerAddressSpace())continue;
    int64_t offset=0;
    if(GetPointerBaseWithConstantOffset(pointer,offset,function.getParent()->getDataLayout())!=&argument || offset)continue;
    if(all_of(returns,[&](ReturnInst *ret){return dominance.dominates(&instruction,ret);}))return true;
  }
  return false;
}
// Option B: describe an original mandatory access, never an inferred caller
// requirement or an optimizer attribute. The native BTF must independently
// match this one scalar object. No array extent or pointer field is granted.
inline llvm::DINodeArray scalarContextAssumptions(llvm::Function &source,
                                                llvm::DIBuilder &debug,
                                                bool requirements=false) {
  using namespace llvm;
  SmallVector<Metadata *,4> tags;
  SmallVector<unsigned,4> selected;
  auto *scope=source.getSubprogram();
  if(source.isVarArg() || !scope || !scope->getType() ||
      scope->getType()->getTypeArray().size()!=source.arg_size()+1)
    return debug.getOrCreateArray(tags);
  for(Argument &argument:source.args()) {
    auto *type=argument.getType();
    if((!type->isPointerTy() && !type->isIntegerTy()) ||
        (type->isIntegerTy() && type->getIntegerBitWidth()>64) ||
        argument.hasByValAttr() || argument.hasStructRetAttr() ||
        argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())
      return debug.getOrCreateArray(tags);
    auto *description=dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[argument.getArgNo()+1]);
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(description)) {
      if(derived->getTag()==dwarf::DW_TAG_pointer_type)break;
      description=derived->getBaseType();
    }
    if(auto *record=dyn_cast_or_null<DICompositeType>(description))
      if(record->getTag()!=dwarf::DW_TAG_enumeration_type)return debug.getOrCreateArray(tags);
  }
  uint64_t offset=0;
  for(Argument &argument:source.args()) {
    auto *type=argument.getType();
    auto *description=scalarArgumentSource(argument,false,true);
    uint64_t bytes=writableScalarExtent(argument,description);
    // Inspect the body even when an earlier pass retained an output profile.
    // Such a profile is a checked call requirement, not a source invariant.
    if(bytes && writableScalarView(argument,source,bytes) &&
        mandatoryScalarContextStore(argument,bytes)) {
      tags.push_back(MDTuple::get(source.getContext(),{
          MDString::get(source.getContext(),"btf_decl_tag"),
          MDString::get(source.getContext(),"ctx:scalar_rw:"+
              std::to_string(offset)+":"+std::to_string(bytes))}));
      selected.push_back(argument.getArgNo()+1);
    }
    if(type->isPointerTy() || (type->isIntegerTy() && type->getIntegerBitWidth()<=64))offset+=8;
    else offset+=source.getParent()->getDataLayout().getTypeAllocSize(type).getFixedValue();
  }
  if(requirements)requireScalarContextOutputs(source,selected);
  return debug.getOrCreateArray(tags);
}
} // namespace ebpfos
