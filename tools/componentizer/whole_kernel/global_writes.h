// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <set>

namespace ebpfos {
// Describe this function's actual fixed stores to native symbols. Bounds,
// storage writability and scalar layout remain verifier obligations. A tag
// on a caller never authorizes a callee, and an unknown destination grants
// nothing. Recompute after lowering so repeated emission cannot retain stale
// source permissions or change executable IR.
inline unsigned describeKernelGlobalWrites(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  const auto &layout=module.getDataLayout();
  for (Function &function:module) {
    auto *scope=function.getSubprogram();
    if (function.isDeclaration() || !scope) continue;
    std::set<std::string> writes;
    for (Instruction &instruction:instructions(function)) {
      Value *destination=nullptr; Type *stored=nullptr;
      if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        destination=store->getPointerOperand();stored=store->getValueOperand()->getType();
      } else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
        destination=atomic->getPointerOperand();stored=atomic->getValOperand()->getType();
      } else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        destination=atomic->getPointerOperand();stored=atomic->getNewValOperand()->getType();
      }
      if (!destination || destination->getType()->getPointerAddressSpace() ||
          !stored->isSized()) continue;
      int64_t offset=0;
      auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(destination,offset,layout));
      if (!global || global->getSection()!=".ksyms" || global->isConstant() ||
          global->isThreadLocal() || offset<0) continue;
      auto bytes=layout.getTypeStoreSize(stored);
      if (bytes.isScalable() || !bytes.getFixedValue() || bytes.getFixedValue()>8) continue;
      writes.insert("write:kernel_global:"+nativeEssentialName(global->getName()).str()+":"+
          std::to_string(offset)+":"+std::to_string(bytes.getFixedValue()));
    }
    SmallVector<Metadata *,8> tags;
    std::set<std::string> previous;
    if (auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations()))
      for (const auto &operand:annotations->operands()) {
        auto *pair=dyn_cast_or_null<MDNode>(operand.get());
        auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast_or_null<MDString>(pair->getOperand(0)):nullptr;
        auto *value=kind ? dyn_cast_or_null<MDString>(pair->getOperand(1)):nullptr;
        if (kind && kind->getString()=="btf_decl_tag" && value &&
            value->getString().starts_with("write:kernel_global:")) previous.insert(value->getString().str());
        else tags.push_back(operand.get());
      }
    if (writes==previous) continue;
    for (const auto &write:writes) tags.push_back(MDTuple::get(module.getContext(),{
        MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),write)}));
    auto *next=DISubprogram::getDistinct(module.getContext(),scope->getScope(),scope->getName(),
        scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),
        scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
        scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),
        scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),
        MDTuple::get(module.getContext(),tags),scope->getTargetFuncName());
    rebaseDebugSubprogram(function,next);++changed;
  }
  return changed;
}
} // namespace ebpfos
