// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"

namespace ebpfos {
// The per-CPU producer selects the instance of this original BTF symbol with
// the stock immediate this_cpu_ptr helper. It is not a source callback call.
// Preserve the symbol, never infer an object from a scalar helper result.
// Native layout, bounds and callback overlays remain the consumer's job;
// the verifier still checks the actual helper and its pointer contract.
inline bool cpuSelectionSymbol(llvm::GlobalVariable &symbol) {
  using namespace llvm;
  if (symbol.getAddressSpace() || symbol.getSection()!=".ksyms" ||
      symbol.hasInitializer() || symbol.isConstant() || symbol.isThreadLocal() ||
      !symbol.hasExternalLinkage())return false;
  SmallVector<std::pair<unsigned,MDNode *>,4> metadata;
  SmallVector<StringRef,32> names;
  symbol.getAllMetadata(metadata);symbol.getContext().getMDKindNames(names);
  for (auto [kind,node]:metadata)if (names[kind]=="ebpfos.percpu.symbol") {
    if (node->getNumOperands()!=2)return false;
    for (auto &operand:node->operands()) {
      auto *id=mdconst::dyn_extract<ConstantInt>(operand);
      if (!id || !id->getType()->isIntegerTy(32) || id->isZero())return false;
    }
    return true;
  }
  return false;
}
inline llvm::GlobalVariable *cpuSelectionSource(llvm::CallBase &call) {
  using namespace llvm;
  if (!isa<CallInst>(call) || call.isInlineAsm() || call.hasOperandBundles() ||
      call.getCallingConv()!=CallingConv::C || call.arg_size()!=1 ||
      !call.getType()->isPointerTy() || call.getType()->getPointerAddressSpace())return nullptr;
  auto *callee=dyn_cast<ConstantExpr>(call.getCalledOperand());
  auto *number=callee && callee->getOpcode()==Instruction::IntToPtr ?
      dyn_cast<ConstantInt>(callee->getOperand(0)) : nullptr;
  auto *symbol=dyn_cast<GlobalVariable>(call.getArgOperand(0));
  return number && number->getType()->isIntegerTy(64) && number->getZExtValue()==154 &&
      symbol && cpuSelectionSymbol(*symbol) ? symbol : nullptr;
}
} // namespace ebpfos
