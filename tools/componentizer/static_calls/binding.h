// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Function.h"
#include "llvm/IR/Constants.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Metadata.h"
namespace ebpfos {
// A bound entry has no executable body until publication. Its dependencies
// are the candidate target set, plus an open edge if discovery is incomplete.
inline llvm::MDNode *binding(const llvm::Function &function) {
  return function.getMetadata("ebpfos.binding");
}
inline bool bindingComplete(const llvm::MDNode &record) {
  return llvm::mdconst::extract<llvm::ConstantInt>(record.getOperand(0))->isOne();
}
inline llvm::SmallVector<llvm::Function *> bindingTargets(const llvm::MDNode &record) {
  llvm::SmallVector<llvm::Function *> targets;
  auto *items=llvm::cast<llvm::MDNode>(record.getOperand(3));
  for(auto &item:items->operands())
    targets.push_back(llvm::cast<llvm::Function>(llvm::cast<llvm::ValueAsMetadata>(item)->getValue()));
  return targets;
}
}
