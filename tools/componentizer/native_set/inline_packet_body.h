// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Instructions.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace ebpfos::native_set {
// The scalar-tail entry already has its complete typed C interface. Copy the
// actual implementation into that entry so unpacking does not add another
// native call or jump. LLVM retains all source accesses and shared globals.
inline llvm::InlineResult inlinePacketBody(llvm::CallInst &call) {
  auto *body=call.getCalledFunction();
  auto *entry=call.getFunction();
  auto previous=entry->getAttributes();
  // The old forwarding entry needed no target attributes. Its copied kernel
  // body does: losing noimplicitfloat/target-features can introduce SIMD and
  // corrupt the caller's FPU state. Keep the original code-generation ABI.
  llvm::AttrBuilder attributes(entry->getContext(),entry->getAttributes().getFnAttrs());
  attributes.merge(llvm::AttrBuilder(entry->getContext(),body->getAttributes().getFnAttrs()));
  attributes.removeAttribute(llvm::Attribute::AlwaysInline);
  attributes.removeAttribute(llvm::Attribute::Speculatable);
  // AllocSize indexes the old formals; it cannot describe packed parameters.
  attributes.removeAttribute(llvm::Attribute::AllocSize);
  llvm::SmallVector<llvm::AttributeSet,5> parameters;
  for(unsigned i=0;i<entry->arg_size();++i)parameters.push_back(previous.getParamAttrs(i));
  entry->setAttributes(llvm::AttributeList::get(entry->getContext(),
      llvm::AttributeSet::get(entry->getContext(),attributes),previous.getRetAttrs(),parameters));
  // The typed tail introduces reads even if the original body only writes.
  entry->setMemoryEffects(body->getMemoryEffects() |
      llvm::MemoryEffects::argMemOnly(llvm::ModRefInfo::Ref));
  llvm::InlineFunctionInfo info;
  auto result=llvm::InlineFunction(call, info);
  if(!result.isSuccess())entry->setAttributes(previous);
  return result;
}
}
