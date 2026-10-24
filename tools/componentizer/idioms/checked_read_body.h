// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DebugInfoMetadata.h"
namespace ebpfos {
inline bool checkedReadBody(llvm::Function &function) {
  using namespace llvm;
  if (function.isDeclaration() || function.isInterposable() ||
      (function.arg_size() != 1 && function.arg_size() != 5) ||
      function.size() != 1 || !function.getReturnType()->isIntegerTy(64) ||
      !function.getArg(0)->getType()->isPointerTy() ||
      function.getArg(0)->getType()->getPointerAddressSpace()) return false;
  for (unsigned index=1;index<function.arg_size();++index)
    if (!function.getArg(index)->getType()->isIntegerTy(64) ||
        (index>1 && !function.getArg(index)->use_empty())) return false;
  auto *scope = function.getSubprogram(); bool untrusted = false;
  if (!scope) return false;
  for (DINode *node : scope->getRetainedNodes()) {
    auto *variable = dyn_cast<DILocalVariable>(node);
    if (!variable || variable->getScope() != scope || variable->getArg() != 1) continue;
    auto *annotations = variable->getAnnotations().get();
    if (!annotations) continue;
    for (const MDOperand &entry : annotations->operands()) {
      auto *tag = dyn_cast_or_null<MDNode>(entry.get());
      if (!tag || tag->getNumOperands() != 2) return false;
      auto *kind = dyn_cast<MDString>(tag->getOperand(0));
      auto *value = dyn_cast<MDString>(tag->getOperand(1));
      if (!kind || !value || kind->getString() != "btf_decl_tag" ||
          value->getString() != "arg:untrusted") return false;
      untrusted = true;
    }
  }
  if (!untrusted) return false;
  LoadInst *read = nullptr; Value *result = nullptr;
  Value *address=function.getArg(0);GetElementPtrInst *offset=nullptr;
  for (Instruction &instruction : instructions(function)) {
    if (isa<DbgVariableIntrinsic>(instruction)) continue;
    if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
      if(offset || read || function.arg_size()!=5 || gep->getPointerOperand()!=function.getArg(0) ||
          gep->getAddressSpace() || !gep->getSourceElementType()->isIntegerTy(8) ||
          gep->getNumIndices()!=1 || *gep->idx_begin()!=function.getArg(1))return false;
      address=offset=gep;continue;
    }
    if (auto *load = dyn_cast<LoadInst>(&instruction)) {
      auto *type = load->getType();
      if (read || load->getPointerOperand() != address || load->isAtomic() ||
          (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
           !type->isIntegerTy(32) && !type->isIntegerTy(64))) return false;
      read = load; result = read; continue;
    }
    if (auto *extend = dyn_cast<ZExtInst>(&instruction)) {
      if (!read || extend->getOperand(0) != read || !extend->getType()->isIntegerTy(64)) return false;
      result = extend; continue;
    }
    if (auto *ret = dyn_cast<ReturnInst>(&instruction)) {
      if (!read || ret->getReturnValue() != result) return false;
      continue;
    }
    return false;
  }
  return read != nullptr;
}

// Outlining an ordinary source read need not retain memory-analysis attributes.
// Its actual body and call ABI establish determinism; volatile reads remain
// valid readers but cannot bound a finite-state source loop.
inline bool ordinaryCheckedReadCall(llvm::CallBase &call) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  if (!callee || callee->isVarArg() || call.isInlineAsm() ||
      call.hasOperandBundles() || call.isConvergent() || call.isMustTailCall() ||
      call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=callee->getCallingConv() || !checkedReadBody(*callee))return false;
  for (Instruction &instruction:instructions(*callee))
    if (auto *load=dyn_cast<LoadInst>(&instruction);load && load->isVolatile())return false;
  return true;
}

} // namespace ebpfos
