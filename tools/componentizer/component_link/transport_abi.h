// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "parameter_debug.h"

namespace component_link {
// The original C signature and the current argument transport can have
// different arities after argument promotion. Retain the latter before
// address-word/packet rewrites, which preserve its argument positions.
// This describes existing values; it supplies no pointer or memory authority.
inline llvm::DISubroutineType *argumentTransport(const llvm::Function &function) {
  auto *record=function.getMetadata("ebpfos.source.transport-abi");
  return record && record->getNumOperands()==1 ?
      llvm::dyn_cast_or_null<llvm::DISubroutineType>(record->getOperand(0)):nullptr;
}
inline bool retainArgumentTransport(llvm::Function &function) {
  using namespace llvm;
  if(function.getMetadata("ebpfos.source.transport-abi") ||
     function.hasFnAttribute("ebpfos.scalar-tail") || function.isVarArg())return false;
  auto *scope=function.getSubprogram();auto *signature=scope ? scope->getType():nullptr;
  if(!signature || signature->getTypeArray().size()!=function.arg_size()+1)return false;
  const auto &layout=function.getParent()->getDataLayout();
  for(auto &argument:function.args())
    if(!parameterTypeMatches(signature->getTypeArray()[argument.getArgNo()+1],argument.getType(),layout))return false;
  function.setMetadata("ebpfos.source.transport-abi",MDNode::get(function.getContext(),{signature}));
  return true;
}
} // namespace component_link
