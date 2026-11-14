// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"
#include <optional>
#include <string>

namespace ebpfos {
// Discovery must not register an absent metadata kind in LLVMContext.
// Inspect the instruction's actual tags, including when unrelated source
// metadata is present; getMetadata(StringRef) can change serialized input.
inline llvm::MDNode *existingCallMetadata(const llvm::Instruction &instruction,
                                               llvm::StringRef wanted) {
  if (!instruction.hasMetadataOtherThanDebugLoc()) return nullptr;
  llvm::SmallVector<std::pair<unsigned,llvm::MDNode *>,4> metadata;
  instruction.getAllMetadataOtherThanDebugLoc(metadata);
  llvm::SmallVector<llvm::StringRef,32> names;
  instruction.getContext().getMDKindNames(names);
  for (auto [kind,node] : metadata)
    if (names[kind] == wanted) return node;
  return nullptr;
}
// Compiler-emitted direct CALLs keep their actual compiled target as an
// operand, including through extraction. The result belongs to that callee,
// not to the exception annotation descriptor.
inline llvm::Function *protectedCallTarget(llvm::CallBase &call) {
  auto *branch=llvm::dyn_cast<llvm::CallBrInst>(&call);
  auto *assembly=llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
  auto *record=existingCallMetadata(call,"ebpfos.asm.protected-call");
  if (!branch || !assembly || !assembly->hasSideEffects() || !record ||
      record->getNumOperands()!=2 || call.arg_empty()) return nullptr;
  auto *target=llvm::dyn_cast<llvm::ValueAsMetadata>(record->getOperand(0));
  auto *id=llvm::mdconst::dyn_extract<llvm::ConstantInt>(record->getOperand(1));
  auto *function=target?llvm::dyn_cast<llvm::Function>(target->getValue()):nullptr;
  if (!function || !id || !id->getType()->isIntegerTy(32) || !id->getZExtValue() ||
      call.getArgOperand(0)!=function || call.arg_size()!=function->arg_size()+1 ||
      call.getType()!=function->getReturnType()) return nullptr;
  for (unsigned i=0;i<function->arg_size();++i)
    if (call.getArgOperand(i+1)->getType()!=function->getArg(i)->getType()) return nullptr;
  return function;
}
// Record the exact footprint of an ordinary protected MOV store.
inline void describeProtectedStoreMemory(llvm::CallBase &call, unsigned argument,
                                     unsigned bytes, bool writes) {
  auto &context = call.getContext();
  call.setMetadata("ebpfos.asm.protected-store.memory", llvm::MDNode::get(context, {
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt32Ty(context), argument)),
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt32Ty(context), bytes)),
      llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt1Ty(context), writes))}));
}
struct ProtectedStoreMemoryAccess { unsigned bytes; bool writes; };
inline std::optional<ProtectedStoreMemoryAccess> protectedStoreMemoryAccess(
    llvm::CallBase &call, llvm::Use &use) {
  auto *branch = llvm::dyn_cast<llvm::CallBrInst>(&call);
  auto *assembly = llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
  auto *store = existingCallMetadata(call, "ebpfos.asm.protected-store");
  bool ordinaryStore = branch && assembly && assembly->hasSideEffects() &&
      store && !store->getNumOperands() && call.getType()->isVoidTy() &&
      (call.arg_size()==1 || call.arg_size()==2) && branch->getNumIndirectDests()==1;
  if (!ordinaryStore ||
      !call.isArgOperand(&use) || call.hasOperandBundles()) return {};
  auto *record = existingCallMetadata(call, "ebpfos.asm.protected-store.memory");
  if (!record || record->getNumOperands() != 3) return {};
  auto number = [&](unsigned index, unsigned bits) -> llvm::ConstantInt * {
    auto *operand = llvm::dyn_cast<llvm::ConstantAsMetadata>(record->getOperand(index));
    auto *value = operand ? llvm::dyn_cast<llvm::ConstantInt>(operand->getValue()) : nullptr;
    return value && value->getType()->isIntegerTy(bits) ? value : nullptr;
  };
  auto *argument = number(0, 32), *bytes = number(1, 32), *writes = number(2, 1);
  if (!argument || !bytes || !writes ||
      argument->getZExtValue() != call.getArgOperandNo(&use) ||
      (bytes->getZExtValue() != 1 && bytes->getZExtValue() != 2 &&
       bytes->getZExtValue() != 4 && bytes->getZExtValue() != 8) ||
      !use->getType()->isPointerTy() || use->getType()->getPointerAddressSpace()) return {};
  if (ordinaryStore && (argument->getZExtValue()!=0 || writes->isZero() ||
      (call.arg_size()==2 && !call.getArgOperand(1)->getType()->isIntegerTy(bytes->getZExtValue()*8))))
    return {};
  return ProtectedStoreMemoryAccess{unsigned(bytes->getZExtValue()), !writes->isZero()};
}
}
