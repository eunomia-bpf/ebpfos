// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"

namespace ebpfos {
// A typed helper replacing a native VAR read retains the source VAR identity.
// This is a type description; the helper's ordinary verifier contract still
// determines pointer provenance and authority.
inline void describeNativeVariableResult(llvm::CallInst &call, llvm::StringRef variable) {
  call.setMetadata("ebpfos.btf.native-var-result", llvm::MDNode::get(
      call.getContext(), llvm::MDString::get(call.getContext(),variable)));
}

// The native FUNC describes r0. Tied argument outputs in the inline-asm
// aggregate are register clobbers, not additional native return values.
inline void describeKoperation(llvm::CallInst &call, unsigned function) {
  call.setMetadata("ebpfos.koperation.func", llvm::MDNode::get(
      call.getContext(), llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(
          llvm::Type::getInt32Ty(call.getContext()), function))));
}

inline unsigned koperationFunction(llvm::Instruction &value) {
  auto *call = llvm::dyn_cast<llvm::CallInst>(&value);
  if (auto *extract = llvm::dyn_cast<llvm::ExtractValueInst>(&value)) {
    if (extract->getNumIndices() != 1 || *extract->idx_begin() != 0) return 0;
    call = llvm::dyn_cast<llvm::CallInst>(extract->getAggregateOperand());
  }
  auto *assembly = call ? llvm::dyn_cast<llvm::InlineAsm>(call->getCalledOperand()) : nullptr;
  if (!assembly || !assembly->hasSideEffects()) return 0;
  auto *record = call->getMetadata("ebpfos.koperation.func");
  auto *operand = record && record->getNumOperands() == 1 ?
      llvm::dyn_cast<llvm::ConstantAsMetadata>(record->getOperand(0)) : nullptr;
  auto *id = operand ? llvm::dyn_cast<llvm::ConstantInt>(operand->getValue()) : nullptr;
  return id && id->getType()->isIntegerTy(32) ? id->getZExtValue() : 0;
}
}
