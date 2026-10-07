// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"

// Clang has already lowered an aggregate result to caller-owned storage.
// BPF uses that explicit pointer ABI. Keep the pointer and every instruction;
// describe the actual ABI in BTF and remove the target-specific sret marker.
inline void explicitAggregateReturn(llvm::Function &function) {
  using namespace llvm;
  if (!function.arg_size() || !function.getArg(0)->hasStructRetAttr()) return;
  auto *scope=function.getSubprogram();
  auto signature=scope && scope->getType() ? scope->getType()->getTypeArray() : DITypeRefArray();
  auto *result=signature.size() ? dyn_cast_or_null<DIType>(signature[0]) : nullptr;
  auto *storage=function.getParamStructRetType(0);
  auto &layout=function.getParent()->getDataLayout();
  if (!function.getReturnType()->isVoidTy() || function.getArg(0)->getType()->getPointerAddressSpace()!=0 ||
      !result || !storage || !storage->isSized() ||
      signature.size()!=function.arg_size() ||
      layout.getTypeAllocSize(storage).isScalable() ||
      result->getSizeInBits()!=layout.getTypeAllocSize(storage).getFixedValue()*8)
    report_fatal_error("aggregate result lacks an exact lowered ABI description");
  DIBuilder debug(*function.getParent(),true);
  auto *pointer=debug.createPointerType(result,layout.getPointerSizeInBits(0));
  SmallVector<Metadata *> types{nullptr,pointer};
  for (unsigned i=1;i<signature.size();++i) types.push_back(signature[i]);
  DenseMap<DILocalVariable *,DILocalVariable *> variables;
  auto remap=[&](DILocalVariable *variable) {
    if (variable->getScope()!=scope || !variable->getArg()) return variable;
    auto found=variables.find(variable);
    if (found!=variables.end()) return found->second;
    auto *updated=DILocalVariable::get(function.getContext(),scope,
        variable->getName(),variable->getFile(),variable->getLine(),variable->getType(),
        variable->getArg()+1,variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
    variables[variable]=updated;
    return updated;
  };
  SmallVector<Metadata *> retained;
  for (DINode *node:scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node)?remap(cast<DILocalVariable>(node)):node);
  retained.push_back(debug.createParameterVariable(scope,"result",1,scope->getFile(),
      scope->getLine(),pointer,false));
  for (Instruction &instruction:instructions(function)) {
    if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
      value->setVariable(remap(value->getVariable()));
    for (DPValue &value:instruction.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
  }
  scope->replaceType(DISubroutineType::get(function.getContext(),scope->getType()->getFlags(),
      scope->getType()->getCC(),MDTuple::get(function.getContext(),types)));
  scope->replaceRetainedNodes(MDTuple::get(function.getContext(),retained));
  function.removeParamAttr(0,Attribute::StructRet);
  for (User *user:function.users())
    if (auto *call=dyn_cast<CallBase>(user))
      if (call->getCalledFunction()==&function) call->removeParamAttr(0,Attribute::StructRet);
  debug.finalize();
}
