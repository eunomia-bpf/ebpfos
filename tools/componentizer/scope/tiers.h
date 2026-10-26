// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/Function.h>
#include <llvm/IR/Metadata.h>
#include <llvm/ADT/SmallVector.h>
#include <llvm/ADT/STLExtras.h>
namespace ebpfos::scope {
// Preparation metadata only. An absent record does not mean fully proven.
inline void record(llvm::Function &function,llvm::StringRef option) {
  llvm::SmallVector<llvm::Metadata *,6> options;
  if(auto *previous=function.getMetadata("ebpfos.verifier.scope"))
    for(const auto &operand:previous->operands())options.push_back(operand.get());
  auto *value=llvm::MDString::get(function.getContext(),option);
  if(!llvm::is_contained(options,value))options.push_back(value);
  function.setMetadata("ebpfos.verifier.scope",llvm::MDNode::get(function.getContext(),options));
}
}
