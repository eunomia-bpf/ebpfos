// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "../plan/koperation_result.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IR/Module.h"
#include <functional>
#include <optional>

namespace ebpfos {
inline llvm::MDNode *sourceGlobalMetadata(const llvm::GlobalVariable &global,llvm::StringRef wanted) {
  llvm::SmallVector<std::pair<unsigned,llvm::MDNode *>,4> records;
  llvm::SmallVector<llvm::StringRef,32> names;
  global.getAllMetadata(records);global.getContext().getMDKindNames(names);
  for(auto [kind,node]:records)if(names[kind]==wanted)return node;
  return nullptr;
}
inline void sourceGlobalDebug(const llvm::GlobalVariable &global,
    llvm::SmallVectorImpl<llvm::DIGlobalVariableExpression *> &out) {
  // Bound descriptors can expose a synthetic loader type. A retained
  // source witness, including an explicitly empty one, remains the source.
  if(auto *node=sourceGlobalMetadata(global,"ebpfos.source.global.debug")) {
    for(auto &operand:node->operands())
      if(auto *description=llvm::dyn_cast_or_null<llvm::DIGlobalVariableExpression>(operand))
        out.push_back(description);
    return;
  }
  global.getDebugInfo(out);
}
// A retained initializer is compiler evidence, not another allocation. LLVM's
// available_externally linkage keeps its source definition without emitting
// storage. Never apply it to an object with a runtime user or a source retention
// request; restore the original linkage if a later compiler step adds a user.
inline llvm::MDNode *initializerWitness(llvm::GlobalVariable &global) {
  return sourceGlobalMetadata(global,"ebpfos.percpu.initializer.witness");
}
inline std::optional<std::pair<llvm::GlobalValue::LinkageTypes,bool>>
initializerWitnessInfo(llvm::GlobalVariable &global) {
  using namespace llvm;
  auto *node=initializerWitness(global);
  auto *linkage=node && node->getNumOperands()==2 ?
      mdconst::dyn_extract<ConstantInt>(node->getOperand(0)):nullptr;
  auto *root=node && node->getNumOperands()==2 ?
      mdconst::dyn_extract<ConstantInt>(node->getOperand(1)):nullptr;
  if (!linkage || !linkage->getType()->isIntegerTy(32) ||
      !root || !root->getType()->isIntegerTy(1))return {};
  unsigned value=linkage->getZExtValue();
  if (value!=GlobalValue::ExternalLinkage && value!=GlobalValue::InternalLinkage &&
      value!=GlobalValue::PrivateLinkage)return {};
  return std::make_pair(static_cast<GlobalValue::LinkageTypes>(value),!root->isZero());
}
inline void recordInitializerWitness(llvm::GlobalVariable &global,bool root) {
  using namespace llvm;
  auto prior=initializerWitnessInfo(global);
  auto linkage=prior?prior->first:global.getLinkage();
  global.setMetadata("ebpfos.percpu.initializer.witness",MDNode::get(global.getContext(),{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(global.getContext()),linkage)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt1Ty(global.getContext()),root))}));
}
inline bool initializerWitnessEligible(llvm::GlobalVariable &global) {
  // The BPF loader consumes this section without an LLVM data reference.
  // Its unused initializer is object metadata, not non-emitting source data.
  return global.getSection()!="license" &&
      !global.getAddressSpace() && !global.isThreadLocal() &&
      !global.isExternallyInitialized() && global.hasInitializer() &&
      (initializerWitnessInfo(global) ||
       (global.hasUniqueInitializer() &&
        (global.hasExternalLinkage() || global.hasInternalLinkage() || global.hasPrivateLinkage())));
}
inline unsigned preserveInitializerWitnesses(llvm::Module &module) {
  using namespace llvm;
  // An unlifted assembler symbol is not necessarily an LLVM operand. Keep
  // storage until every nonempty asm operation has its compiler call ABI.
  // If a later pass introduces opaque asm, restore already retired objects
  // and their declaration debug records too; skipping this walk is too late.
  bool opaqueAssembly=!module.getModuleInlineAsm().empty();
  for(auto &function:module)for(auto &block:function)for(auto &instruction:block)
    if(auto *call=dyn_cast<CallBase>(&instruction))
      if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
        if(!assembly->getAsmString().empty() && !koperationFunction(instruction))opaqueAssembly=true;
  SmallPtrSet<GlobalVariable *,32> candidates,live;
  SmallVector<GlobalVariable *,16> pending;
  for (auto &global:module.globals())
    if (auto info=initializerWitnessInfo(global);info && info->second &&
        initializerWitnessEligible(global))pending.push_back(&global);
  auto references=[](Constant *value,SmallVectorImpl<GlobalVariable *> &out) {
    SmallVector<Constant *,16> work{value};SmallPtrSet<Constant *,32> seen;
    while (!work.empty()) {
      auto *next=work.pop_back_val();if(!seen.insert(next).second)continue;
      if(auto *global=dyn_cast<GlobalVariable>(next))out.push_back(global);
      else if(!isa<GlobalValue>(next))
        for(auto &operand:next->operands())
          if(auto *constant=dyn_cast<Constant>(operand))work.push_back(constant);
    }
  };
  while(!pending.empty()) {
    auto *global=pending.pop_back_val();
    if(!candidates.insert(global).second)continue;
    if(global->hasInitializer() && !initializerWitnessEligible(*global)) {
      candidates.erase(global);continue;
    }
    if(global->hasInitializer())references(global->getInitializer(),pending);
  }
  for(auto *global:candidates) {
    if(opaqueAssembly) { live.insert(global);continue; }
    SmallPtrSet<User *,32> seen;
    std::function<bool(User *)> runtime=[&](User *user) {
      if(!seen.insert(user).second)return false;
      if(auto *owner=dyn_cast<GlobalVariable>(user)) {
        if(candidates.contains(owner))return false;
        auto info=initializerWitnessInfo(*global);
        return owner->getName()!="llvm.compiler.used" || !info || !info->second;
      }
      if(isa<GlobalValue>(user) || !isa<Constant>(user))return true;
      for(auto *next:user->users())if(runtime(next))return true;
      return false;
    };
    for(auto *user:global->users())if(runtime(user)) {
      live.insert(global);pending.push_back(global);break;
    }
  }
  // If an object is live, its complete initializer dependency graph is live.
  while(!pending.empty()) {
    auto *global=pending.pop_back_val();SmallVector<GlobalVariable *,16> dependencies;
    if(global->hasInitializer())references(global->getInitializer(),dependencies);
    for(auto *dependency:dependencies)
      if(candidates.contains(dependency) && live.insert(dependency).second)
        pending.push_back(dependency);
  }
  unsigned changed=0;
  for(auto *global:candidates) {
    auto info=initializerWitnessInfo(*global);
    if(live.contains(global)) {
      if(info && global->hasAvailableExternallyLinkage()) {
        global->setLinkage(info->first);++changed;
      }
      SmallVector<DIGlobalVariableExpression *,2> descriptions;
      global->getDebugInfo(descriptions);
      if(descriptions.empty())if(auto *node=sourceGlobalMetadata(*global,"ebpfos.source.global.debug")) {
        for(auto &operand:node->operands())
          if(auto *description=dyn_cast_or_null<DIGlobalVariableExpression>(operand))
            global->addDebugInfo(description);
        ++changed;
      }
    } else {
      if(global->hasInitializer() && !info)recordInitializerWitness(*global,false);
      if(global->hasInitializer() && !global->hasAvailableExternallyLinkage()) {
        global->setLinkage(GlobalValue::AvailableExternallyLinkage);++changed;
      }
      // There is no emitted storage location for these definitions or their
      // declaration-only dependencies. Keep debug declarations as source
      // evidence, without emitting orphan BTF VARs for them.
      SmallVector<DIGlobalVariableExpression *,2> descriptions;
      global->getDebugInfo(descriptions);
      if(!descriptions.empty()) {
        SmallVector<Metadata *,2> records(descriptions.begin(),descriptions.end());
        global->setMetadata("ebpfos.source.global.debug",MDNode::get(module.getContext(),records));
        global->eraseMetadata(LLVMContext::MD_dbg);++changed;
      }
    }
  }
  return changed;
}
// Function extraction can materialize objects solely from source metadata.
// Retain those initializers without allocating duplicate storage; subsequent
// lowering restores the original linkage if an actual data use appears.
inline unsigned retainUnitInitializerWitnesses(llvm::Module &module) {
  unsigned recorded=0;
  for(auto &global:module.globals())
    // Metadata can retain dangling aggregate/cast users. Check live uses
    // without destroying those constants and their source evidence.
    if(global.hasZeroLiveUses() && initializerWitnessEligible(global) &&
       !initializerWitnessInfo(global)) {
      recordInitializerWitness(global,true);++recorded;
    }
  return recorded+preserveInitializerWitnesses(module);
}
}
