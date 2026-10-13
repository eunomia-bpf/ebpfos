// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"

namespace ebpfos {
// Produced only after matching the complete retained helper body. This is a
// scalar data read, not an indirect source callback or callback-storage read.
inline bool stockScalarHelperRead(llvm::CallBase &call) {
  using namespace llvm;
  if(!isa<CallInst>(call) || call.isInlineAsm() || call.hasOperandBundles() ||
      call.arg_size() || !call.getType()->isIntegerTy(64) ||
      call.getCallingConv()!=CallingConv::C || !call.onlyReadsMemory())return false;
  auto *cast=dyn_cast<ConstantExpr>(call.getCalledOperand());
  auto *number=cast && cast->getOpcode()==Instruction::IntToPtr ?
      dyn_cast<ConstantInt>(cast->getOperand(0)) : nullptr;
  if(!number || number->getZExtValue()!=8)return false; // BPF_FUNC_get_smp_processor_id
  SmallVector<StringRef,32> names;call.getContext().getMDKindNames(names);
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;call.getAllMetadata(metadata);
  for(auto [kind,node]:metadata)if(names[kind]=="ebpfos.stock.scalar.read") {
    if(node->getNumOperands()!=2)return false;
    auto *name=dyn_cast<MDString>(node->getOperand(0));
    auto *width=mdconst::dyn_extract<ConstantInt>(node->getOperand(1));
    return name && name->getString()=="bpf_get_smp_processor_id" && width &&
        width->getZExtValue()==32;
  }
  return false;
}
} // namespace ebpfos
