// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_set/native_entry_convention.h"
#include "../debug_linkage.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"

namespace wk {
inline bool hasPrunedRegisterParameters(llvm::Function &function) {
  using namespace llvm;
  using ABI=ebpfos::native_set::NativeEntryConvention;
  auto *scope=function.getSubprogram();auto *signature=scope ? scope->getType() : nullptr;
  if(!signature || function.isVarArg() || signature->getTypeArray().size()<=function.arg_size()+1)
    return false;
  auto types=signature->getTypeArray();
  if(!ABI::sourceRegister(function.getReturnType(),dyn_cast_or_null<DIType>(types[0])))return false;
  for(unsigned index=1;index<types.size();++index) {
    auto *type=ABI::unqualifiedSource(dyn_cast_or_null<DIType>(types[index]));
    if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type);
        pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type)continue;
    if(!type || !type->getSizeInBits() || type->getSizeInBits()>64 ||
        !ABI::sourceRegister(IntegerType::get(function.getContext(),type->getSizeInBits()),type))return false;
  }
  return true;
}
// IPO can remove an unused formal from a private function while its
// source debug prototype keeps that slot. BTF must describe the actual calls,
// or the JIT's incoming stack area disagrees with the source prototype.
// Native entries are excluded by the caller; address escapes refuse this cut.
inline bool describePrunedPrivateParameters(llvm::Function &function) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  auto *signature=scope ? scope->getType() : nullptr;
  if(!signature || function.isVarArg())return false;
  auto types=signature->getTypeArray();
  if(types.size()<=function.arg_size()+1)return false;
  for(Use &use:function.uses()) {
    auto *call=dyn_cast<CallBase>(use.getUser());
    if(!call || &use!=&call->getCalledOperandUse() || call->hasOperandBundles() ||
        call->getFunctionType()!=function.getFunctionType())return false;
  }
  using ABI=ebpfos::native_set::NativeEntryConvention;
  if(!ABI::sourceRegister(function.getReturnType(),dyn_cast_or_null<DIType>(types[0])))return false;
  SmallVector<unsigned,8> original(function.arg_size(),0);
  for(Instruction &instruction:function.getEntryBlock()) {
    auto inspect=[&](DILocalVariable *variable,DIExpression *expression,Value *value) {
      auto *argument=dyn_cast<Argument>(value);
      if(!argument || argument->getParent()!=&function || variable->getScope()!=scope ||
          !variable->getArg() || variable->getArg()>=types.size())return;
      unsigned index=variable->getArg();
      auto *type=dyn_cast_or_null<DIType>(types[index]);
      if(ABI::sourceRegister(argument->getType(),type) && ABI::sourceBinding(*argument,type,expression))
        original[argument->getArgNo()]=!original[argument->getArgNo()] ||
            original[argument->getArgNo()]==index ? index : ~0U;
    };
    if(auto *value=dyn_cast<DbgValueInst>(&instruction);value && value->getNumVariableLocationOps()==1)
      inspect(value->getVariable(),value->getExpression(),value->getVariableLocationOp(0));
    for(DPValue &value:instruction.getDbgValueRange())
      if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
        inspect(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0));
    if(!isa<DbgInfoIntrinsic>(instruction) &&
        !(isa<AllocaInst>(instruction) && cast<AllocaInst>(instruction).isStaticAlloca()))break;
  }
  DenseMap<unsigned,unsigned> positions;
  for(unsigned index=0;index<original.size();++index)
    if(!original[index] || original[index]==~0U ||
        !positions.try_emplace(original[index],index+1).second)return false;
  for(unsigned index=1;index<types.size();++index)if(!positions.count(index)) {
    auto *type=ABI::unqualifiedSource(dyn_cast_or_null<DIType>(types[index]));
    auto *pointer=dyn_cast_or_null<DIDerivedType>(type);
    bool erasedPointer=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type;
    if(!erasedPointer && (!type || !type->getSizeInBits() || type->getSizeInBits()>64 ||
        !ABI::sourceRegister(IntegerType::get(function.getContext(),type->getSizeInBits()),type)))return false;
    for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
      if(variable->getScope()==scope && variable->getArg()==index &&
          !variable->getAnnotations().empty())return false;
  }
  auto &context=function.getContext();
  if(!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi",MDNode::get(context,{signature}));
  auto *revised=MDNode::replaceWithDistinct(scope->clone());
  ebpfos::rebaseDebugSubprogram(function,revised);scope=revised;
  DenseMap<DILocalVariable *,DILocalVariable *> locals;
  auto remap=[&](DILocalVariable *variable) {
    if(variable->getScope()!=scope || !variable->getArg())return variable;
    auto [found,inserted]=locals.try_emplace(variable,nullptr);
    if(inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
        variable->getFile(),variable->getLine(),variable->getType(),positions.lookup(variable->getArg()),
        variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
    return found->second;
  };
  SmallVector<Metadata *,8> retained,physical{types[0]};
  for(unsigned index:original)physical.push_back(types[index]);
  for(DINode *node:scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
  for(Instruction &instruction:instructions(function)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
    for(DPValue &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
  }
  scope->replaceType(DISubroutineType::get(context,signature->getFlags(),signature->getCC(),
      MDTuple::get(context,physical)));
  scope->replaceRetainedNodes(MDTuple::get(context,retained));
  return true;
}
}
