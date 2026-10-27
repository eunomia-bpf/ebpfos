// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "tiers.h"
#include <llvm/IR/Constants.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>

namespace ebpfos::scope {
// Preserve indirect calls in BPF. The verifier checks the actual producer
// of every target and the field's BTF prototype; the compiler need not find
// or enumerate targets. No source instruction or argument is rewritten.
inline bool usesCallx(const llvm::Module &module) {
  auto *flag=module.getModuleFlag("ebpfos.callx");
  auto *value=llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(flag);
  return value && value->isOne();
}
inline unsigned preserveCallx(llvm::Module &module) {
  if(!usesCallx(module))module.addModuleFlag(llvm::Module::Error,"ebpfos.callx",1);
  unsigned calls=0;
  for(auto &function:module)for(auto &instruction:llvm::instructions(function)) {
    auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction);
    if(!call || call->isInlineAsm())continue;
    auto *target=call->getCalledOperand()->stripPointerCastsAndAliases();
    if(llvm::isa<llvm::Function>(target))continue;
    // Constant helper numbers are BPF immediate calls, not callx.
    if(auto *constant=llvm::dyn_cast<llvm::ConstantExpr>(target))
      if(constant->getOpcode()==llvm::Instruction::IntToPtr &&
         llvm::isa<llvm::ConstantInt>(constant->getOperand(0)))continue;
    record(function,"C");++calls;
  }
  return calls;
}
}
