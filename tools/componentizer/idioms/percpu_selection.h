// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "source_initializer_witnesses.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Metadata.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"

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
// Exposing a template changes its storage representation, not the functions
// originally stored in it. Keep the actual constant as a compiler source
// effect; it is neither runtime storage nor a read-only assertion.
inline void retainCpuInitializer(llvm::GlobalVariable &symbol) {
  using namespace llvm;
  if (symbol.getAddressSpace() || !symbol.getSection().starts_with(".data..percpu") ||
      !symbol.hasDefinitiveInitializer() || symbol.isExternallyInitialized() ||
      symbol.isConstant() || symbol.isThreadLocal())return;
  symbol.setMetadata("ebpfos.percpu.initializer",MDNode::get(symbol.getContext(),
      ConstantAsMetadata::get(symbol.getInitializer())));
  // Metadata references are not ordinary LLVM uses. Retain the original
  // address-taking/liveness of its referenced symbols when storage vanishes.
  SmallVector<Constant *,16> pending{symbol.getInitializer()};
  SmallPtrSet<Constant *,32> seen;SmallVector<GlobalValue *,8> referenced;
  SmallPtrSet<GlobalValue *,16> retained;
  if(auto *used=symbol.getParent()->getGlobalVariable("llvm.compiler.used"))
    if(used->hasInitializer())
      for(auto &operand:used->getInitializer()->operands())
        if(auto *value=dyn_cast<GlobalValue>(operand->stripPointerCasts()))retained.insert(value);
  while (!pending.empty()) {
    auto *value=pending.pop_back_val();if (!seen.insert(value).second)continue;
    if (auto *global=dyn_cast<GlobalValue>(value)) {
      referenced.push_back(global);
      if(auto *data=dyn_cast<GlobalVariable>(global))
        if(initializerWitnessEligible(*data) && !retained.contains(data))
          recordInitializerWitness(*data,true);
    }
    else for (auto &operand:value->operands())
      if (auto *constant=dyn_cast<Constant>(operand.get()))pending.push_back(constant);
  }
  if (!referenced.empty())appendToCompilerUsed(*symbol.getParent(),referenced);
}
inline llvm::Constant *cpuSelectionInitializer(llvm::GlobalVariable &symbol) {
  using namespace llvm;
  if (!cpuSelectionSymbol(symbol))return nullptr;
  SmallVector<std::pair<unsigned,MDNode *>,4> metadata;
  SmallVector<StringRef,32> names;
  symbol.getAllMetadata(metadata);symbol.getContext().getMDKindNames(names);
  for (auto [kind,node]:metadata)if (names[kind]=="ebpfos.percpu.initializer") {
    auto *constant=node->getNumOperands()==1 ?
        dyn_cast<ConstantAsMetadata>(node->getOperand(0)) : nullptr;
    auto *value=constant ? constant->getValue() : nullptr;
    return value && value->getType()==symbol.getValueType() ? value : nullptr;
  }
  return nullptr;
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
