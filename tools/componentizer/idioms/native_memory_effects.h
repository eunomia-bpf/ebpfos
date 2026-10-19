// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"
#include <optional>
#include <vector>

namespace ebpfos {
struct NativeScalarAccess {
  unsigned argument;
  int64_t offset;
  unsigned bytes;
  bool reads, writes;
};
// Complete, body-derived fixed accesses. The consumer must still check every
// actual address against its source storage domains. This is no call contract
// or LLVM optimization attribute and supplies no memory permission.
inline std::optional<std::vector<NativeScalarAccess>> nativeScalarMemory(llvm::CallBase &call) {
  using namespace llvm;
  auto *callee=dyn_cast<Function>(call.getCalledOperand()->stripPointerCasts());
  if(!callee || !callee->isDeclaration() || callee->getSection()!=".ksyms" ||
      call.hasOperandBundles() || call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=CallingConv::C || callee->getCallingConv()!=CallingConv::C)
    return std::nullopt;
  auto *entry=callee->getMetadata("ebpfos.native.entry");
  auto *effects=callee->getMetadata("ebpfos.native.scalar-memory");
  if(!entry || entry->getNumOperands()!=4 || !effects || !effects->getNumOperands())
    return std::nullopt;
  auto *native=dyn_cast<MDString>(entry->getOperand(1));
  if(!native || native->getString()!=callee->getName())return std::nullopt;
  std::vector<NativeScalarAccess> result;
  for(auto &operand:effects->operands()) {
    auto *access=dyn_cast_or_null<MDNode>(operand.get());
    if(!access || access->getNumOperands()!=5)return std::nullopt;
    auto number=[&](unsigned i,unsigned bits)->ConstantInt * {
      auto *value=dyn_cast_or_null<ConstantAsMetadata>(access->getOperand(i));
      auto *integer=value ? dyn_cast<ConstantInt>(value->getValue()) : nullptr;
      return integer && integer->getBitWidth()==bits ? integer : nullptr;
    };
    auto *argument=number(0,32),*offset=number(1,64),*bytes=number(2,32);
    auto *reads=number(3,1),*writes=number(4,1);
    if(!argument || !offset || !bytes || !reads || !writes ||
        argument->getZExtValue()>=call.arg_size())return std::nullopt;
    auto *address=call.getArgOperand(argument->getZExtValue());
    if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace() ||
       (bytes->getZExtValue()!=1 && bytes->getZExtValue()!=2 &&
        bytes->getZExtValue()!=4 && bytes->getZExtValue()!=8) ||
       (!reads->getZExtValue() && !writes->getZExtValue()))return std::nullopt;
    result.push_back({unsigned(argument->getZExtValue()),offset->getSExtValue(),
      unsigned(bytes->getZExtValue()),bool(reads->getZExtValue()),bool(writes->getZExtValue())});
  }
  return result;
}
// The old empty effect marker could be derived from an ordinary call's
// mutable memory attributes. Withdraw it: only the closed-source/intrinsic
// producer or the complete retained machine-body proof emits this summary.
inline llvm::MDNode *nativeMemoryProof(llvm::LLVMContext &context) {
  return llvm::MDNode::get(context,{llvm::MDString::get(context,"closed-source-and-intrinsic-effects")});
}
// NativeSet proves this from the selected image's complete retained body.
// It is an effect fact, not a readonly/nomemory optimization attribute.
inline bool nativeAddressableMemoryFact(llvm::Function &callee,llvm::StringRef fact) {
  using namespace llvm;
  if(!callee.isDeclaration() || callee.getSection()!=".ksyms" ||
     callee.getCallingConv()!=CallingConv::C)return false;
  SmallVector<StringRef,32> names;callee.getContext().getMDKindNames(names);
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;callee.getAllMetadata(metadata);
  MDNode *entry=nullptr,*effects=nullptr;
  for(auto [kind,node]:metadata) {
    if(names[kind]=="ebpfos.native.entry")entry=node;
    if(names[kind]==fact)effects=node;
  }
  auto *proof=effects && effects->getNumOperands()==1 ? dyn_cast<MDString>(effects->getOperand(0)):nullptr;
  if(!proof || proof->getString()!="closed-source-and-intrinsic-effects" ||
     !entry || entry->getNumOperands()!=4)return false;
  auto *native=dyn_cast<MDString>(entry->getOperand(1));
  return native && native->getString()==callee.getName();
}
inline bool nativeAddressableMemoryFact(llvm::CallBase &call,llvm::StringRef fact) {
  using namespace llvm;
  auto *callee=dyn_cast<Function>(call.getCalledOperand()->stripPointerCasts());
  return callee && !call.hasOperandBundles() &&
      call.getFunctionType()==callee->getFunctionType() &&
      call.getCallingConv()==CallingConv::C && nativeAddressableMemoryFact(*callee,fact);
}
inline bool nativeAddressableMemoryFree(llvm::CallBase &call) {
  return nativeAddressableMemoryFact(call,"ebpfos.native.addressable-memory-free");
}
inline bool nativeAddressableMemoryReadOnly(llvm::CallBase &call) {
  return nativeAddressableMemoryFact(call,"ebpfos.native.addressable-memory-read-only");
}
} // namespace ebpfos
