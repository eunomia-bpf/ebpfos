// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"

namespace ebpfos {
// NativeSet proves this from the selected image's complete retained body.
// It is an effect fact, not a readonly/nomemory optimization attribute.
inline bool nativeAddressableMemoryFree(llvm::CallBase &call) {
  using namespace llvm;
  auto *callee=dyn_cast<Function>(call.getCalledOperand()->stripPointerCasts());
  if(!callee || !callee->isDeclaration() || callee->getSection()!=".ksyms" ||
      call.hasOperandBundles() || call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=CallingConv::C || callee->getCallingConv()!=CallingConv::C)return false;
  SmallVector<StringRef,32> names;call.getContext().getMDKindNames(names);
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;callee->getAllMetadata(metadata);
  MDNode *entry=nullptr,*effects=nullptr;
  for(auto [kind,node]:metadata) {
    if(names[kind]=="ebpfos.native.entry")entry=node;
    if(names[kind]=="ebpfos.native.addressable-memory-free")effects=node;
  }
  if(!effects || effects->getNumOperands() || !entry || entry->getNumOperands()!=4)return false;
  auto *native=dyn_cast<MDString>(entry->getOperand(1));
  return native && native->getString()==callee->getName();
}
} // namespace ebpfos
