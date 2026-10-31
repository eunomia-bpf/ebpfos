// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_import_names.h"
#include "llvm/IR/InstIterator.h"
#include <optional>
namespace ebpfos::native_set {
// LLVM's call merging can drop arbitrary instruction metadata even when both
// calls carry the same node. Equal call-site attributes survive that merge.
// Carry the already checked import, never infer an import from .ksyms alone.
inline std::optional<std::string> nativeCallKey(const llvm::MDNode *record) {
  using namespace llvm;
  if(!record || record->getNumOperands()!=4)return {};
  auto *source=dyn_cast<MDString>(record->getOperand(0));
  auto *native=dyn_cast<MDString>(record->getOperand(1));
  auto *function=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
  auto *prototype=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
  if(!source || source->getString().empty() || !native || native->getString().empty() ||
      !function || !function->getType()->isIntegerTy(32) || function->isZero() ||
      !prototype || !prototype->getType()->isIntegerTy(32) || prototype->isZero())return {};
  return native->getString().str()+":"+std::to_string(function->getZExtValue())+
      ":"+std::to_string(prototype->getZExtValue());
}
inline void markNativeCall(llvm::CallBase &call,llvm::MDNode *record) {
  call.setMetadata("ebpfos.native.entry",record);
  call.removeFnAttr("ebpfos.native.call");
  if(auto key=nativeCallKey(record))call.addFnAttr(llvm::Attribute::get(
      call.getContext(),"ebpfos.native.call",*key));
}
// Import identity is independent of the physical argument/result classes.
// Consumers that require the older register-only interface check it below.
inline const llvm::MDNode *nativeCallBinding(const llvm::CallBase &call) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  if(!isa<CallInst>(call) || !callee || !callee->isDeclaration() ||
      callee->getSection()!=".ksyms" || callee->getAddressSpace() ||
      call.hasOperandBundles() || call.isMustTailCall() ||
      call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=CallingConv::C || callee->getCallingConv()!=CallingConv::C)return nullptr;
  auto *declaration=callee->getMetadata("ebpfos.native.entry");
  auto expected=nativeCallKey(declaration);if(!expected)return nullptr;
  auto *name=cast<MDString>(declaration->getOperand(1));
  if(name->getString()!=callee->getName() &&
      name->getString()!=ebpfos::nativeEssentialName(callee->getName()))return nullptr;
  // Existing per-call metadata is authoritative. An inconsistent record is
  // never replaced by an attribute or a declaration's unchecked assertion.
  if(auto *actual=call.getMetadata("ebpfos.native.entry")) {
    auto key=nativeCallKey(actual);return key && *key==*expected ? actual:nullptr;
  }
  auto witness=call.getFnAttr("ebpfos.native.call");
  return witness.isStringAttribute() && witness.getValueAsString()==*expected ? declaration:nullptr;
}
inline const llvm::MDNode *checkedNativeCall(const llvm::CallBase &call) {
  using namespace llvm;
  auto *record=nativeCallBinding(call);
  if(!record || call.getCalledFunction()->isVarArg() || call.arg_size()>5)return nullptr;
  auto physical=[](Type *type,bool result=false) {
    return (result && type->isVoidTy()) ||
        (type->isIntegerTy() && type->getIntegerBitWidth()<=64) ||
        (type->isPointerTy() && !type->getPointerAddressSpace());
  };
  if(!physical(call.getType(),true))return nullptr;
  for(Value *value:call.args())if(!physical(value->getType()))return nullptr;
  return record;
}
inline unsigned restoreNativeCallWitnesses(llvm::Module &module) {
  using namespace llvm;
  unsigned restored=0;
  for(Function &function:module)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<CallBase>(&instruction);call &&
        !call->getMetadata("ebpfos.native.entry"))
      if(auto *record=checkedNativeCall(*call)) {
        call->setMetadata("ebpfos.native.entry",const_cast<MDNode *>(record));++restored;
      }
  return restored;
}
}
