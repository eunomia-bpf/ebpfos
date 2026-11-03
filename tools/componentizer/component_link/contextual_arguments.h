// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "typed_memory_writers.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Transforms/IPO/AlwaysInliner.h"
#include <map>
#include <set>

namespace component_link {
// Choosing caller-state verification or inlining must not erase a source
// interface obligation. Reuse the memory inliner's source proofs at every
// direct call. Address uses retain their independently checked contract.
inline bool callerStatePreservesContracts(llvm::Function &function) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (!scope) return true;
  bool contracted = !scope->getAnnotations().empty();
  auto annotatedType = [](DIType *type) {
    SmallPtrSet<DIType *, 8> seen;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      if (!seen.insert(type).second) break;
      if (!derived->getAnnotations().empty()) return true;
      type = derived->getBaseType();
    }
    return false;
  };
  if (scope->getType()) {
    auto signature = scope->getType()->getTypeArray();
    if (signature.size() && annotatedType(dyn_cast_or_null<DIType>(signature[0])))
      return false;
    for (Metadata *type : signature)
      contracted |= annotatedType(dyn_cast_or_null<DIType>(type));
  }
  for (DINode *node : scope->getRetainedNodes())
    if (auto *variable = dyn_cast<DILocalVariable>(node);
        variable && variable->getScope() == scope && variable->getArg()) {
      if (variable->getArg() > function.arg_size() &&
          (!variable->getAnnotations().empty() || annotatedType(variable->getType())))
        return false;
      contracted |= !variable->getAnnotations().empty() || annotatedType(variable->getType());
    }
  if (!contracted) return true;
  if (function.hasAddressTaken(nullptr, false, true, true, true)) return false;
  bool called = false;
  for (User *user : function.users()) {
    auto *call = dyn_cast<CallInst>(user);
    if (!call || call->getCalledFunction() != &function) return false;
    called = true;
    SmallVector<unsigned, 2> checks;
    if (!memoryInlineContracts(*call, checks) || !checks.empty()) return false;
  }
  return called;
}
// Independently checked BPF globals return scalars. A private C helper can
// return a pointer in its real callers' verifier states, preserving the actual
// object, offset, nullability and lifetime rather than encoding address bits.
// The linker separately keeps component exports and entry functions global.
inline bool hasContextualResult(const llvm::Function &function) {
  return function.getReturnType()->isPointerTy() &&
      !function.getReturnType()->getPointerAddressSpace();
}
// BPF also rejects a static callee returning a caller's stack pointer. Inline
// private pointer-result helpers when an actual argument comes from an alloca.
// LLVM owns cloning, recursion handling and debug scopes. Each iteration marks
// previously unmarked functions, so exposing a nested call terminates too.
inline void inlineStackPointerResults(
    llvm::Module &module,
    const llvm::SmallPtrSetImpl<llvm::Function *> &eligible) {
  for (;;) {
    llvm::SmallPtrSet<llvm::Function *, 32> selected;
    std::map<std::string, std::set<std::string>> callers;
    for (llvm::Function &caller : module)
      for (llvm::Instruction &instruction : llvm::instructions(caller)) {
        auto *call = llvm::dyn_cast<llvm::CallBase>(&instruction);
        if (!call) continue;
        auto *callee = llvm::dyn_cast<llvm::Function>(
            call->getCalledOperand()->stripPointerCasts());
        if (!callee || !eligible.contains(callee) ||
            (!callee->hasFnAttribute(llvm::Attribute::AlwaysInline) &&
             !callerStatePreservesContracts(*callee))) continue;
        callers[callee->getName().str()].insert(caller.getName().str());
        if (callee->hasFnAttribute(llvm::Attribute::AlwaysInline)) continue;
        for (llvm::Value *argument : call->args())
          if (argument->getType()->isPointerTy() &&
              llvm::isa<llvm::AllocaInst>(llvm::getUnderlyingObject(argument))) {
            selected.insert(callee);
            break;
          }
      }
    if (selected.empty()) return;
    for (llvm::Function *function : selected) {
      function->removeFnAttr(llvm::Attribute::NoInline);
      function->addFnAttr(llvm::Attribute::AlwaysInline);
      llvm::outs() << "inline_stack_pointer_result " << function->getName() << '\n';
    }
    llvm::legacy::PassManager passes;
    passes.add(llvm::createAlwaysInlinerLegacyPass());
    passes.run(module);
    // A removed private definition has become code in these actual callers.
    // Preserve that compiler fact across later DCE and component packaging.
    for (const auto &[name, holders] : callers)
      if (!module.getFunction(name))
        for (const auto &holder : holders)
          module.getOrInsertNamedMetadata("ebpfos.inlined.calls")->addOperand(
            llvm::MDNode::get(module.getContext(), {
              llvm::MDString::get(module.getContext(), name),
              llvm::MDString::get(module.getContext(), holder)}));
  }
}
// A retained object writer can require the actual caller state even when
// its inferred nominal contract is non-NULL. Private helpers keep that state;
// public entries and component exports retain their checked interfaces.
inline bool hasRequiredObjectArguments(llvm::Function &function) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  if(!scope)return false;
  for(Argument &argument:function.args()) {
    unsigned index=argument.getArgNo();
    if(!function.getAttributes().hasParamAttr(index,"ebpfos.typed.object"))continue;
    // A NULL-observing typed writer still needs its actual caller state
    // after other parameters become byte-memory interfaces. Source contracts
    // and public/exported interfaces keep their existing checks below.
    bool observesNull=false;
    for(User *user:argument.users())if(auto *compare=dyn_cast<ICmpInst>(user))
      observesNull|=compare->isEquality() &&
          (isa<ConstantPointerNull>(compare->getOperand(0)) ||
           isa<ConstantPointerNull>(compare->getOperand(1)));
    if(observesNull)for(Instruction &instruction:instructions(function)) {
      Value *address=nullptr;
      if(auto *store=dyn_cast<StoreInst>(&instruction))address=store->getPointerOperand();
      else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))address=atomic->getPointerOperand();
      else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))address=atomic->getPointerOperand();
      else if(auto *memory=dyn_cast<MemIntrinsic>(&instruction))address=memory->getRawDest();
      if(address && getUnderlyingObject(address)==&argument)return true;
    }
    auto extent=function.getAttributes().getParamAttr(index,"ebpfos.record.writer.extent");
    uint64_t bytes=0;
    if(!extent.isStringAttribute() || extent.getValueAsString().getAsInteger(10,bytes) || !bytes)continue;
    bool nullable=false,requiredProfile=false;
    for(DINode *node:scope->getRetainedNodes()) {
      auto *variable=dyn_cast<DILocalVariable>(node);
      if(!variable || variable->getScope()!=scope || variable->getArg()!=index+1)continue;
      if(variable->getAnnotations().empty())continue;
      for(Metadata *entry:variable->getAnnotations()->operands()) {
        auto *pair=dyn_cast<MDTuple>(entry);
        if(!pair || pair->getNumOperands()!=2)continue;
        auto *kind=dyn_cast<MDString>(pair->getOperand(0));
        auto *value=dyn_cast<MDString>(pair->getOperand(1));
        nullable |= kind && value && kind->getString()=="btf_decl_tag" && value->getString()=="arg:nullable";
        requiredProfile |= variable->getAnnotations().size()==1 && kind && value &&
            kind->getString()=="btf_decl_tag" && value->getString()=="arg:trusted";
      }
    }
    if((nullable || requiredProfile) && ebpfos::requiresIncomingMemoryObject(argument,bytes))return true;
  }
  return false;
}
// A source void/code pointer supplies no standalone memory extent. Do not
// fabricate one: private members retain the ordinary caller verifier state.
// This only chooses linkage; it changes no instruction, type, annotation,
// budget, address target set or cross-component interface.
inline bool hasContextualArguments(llvm::Function &function) {
  auto *scope = function.getSubprogram();
  if (!scope || !scope->getType()) return false;
  auto signature = scope->getType()->getTypeArray();
  if (signature.size() != function.arg_size() + 1) return false;
  auto unqualified = [](llvm::DIType *type) {
    while (auto *derived = llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
      unsigned tag = derived->getTag();
      if (tag != llvm::dwarf::DW_TAG_typedef &&
          tag != llvm::dwarf::DW_TAG_const_type &&
          tag != llvm::dwarf::DW_TAG_volatile_type &&
          tag != llvm::dwarf::DW_TAG_restrict_type) break;
      type = derived->getBaseType();
    }
    return type;
  };
  for (const llvm::Argument &argument : function.args()) {
    if (!argument.getType()->isPointerTy() ||
        argument.getType()->getPointerAddressSpace()) continue;
    auto *pointer = llvm::dyn_cast_or_null<llvm::DIDerivedType>(unqualified(
        llvm::dyn_cast_or_null<llvm::DIType>(signature[argument.getArgNo()+1])));
    if (!pointer || pointer->getTag() != llvm::dwarf::DW_TAG_pointer_type) continue;
    auto *base = unqualified(pointer->getBaseType());
    if (!base || llvm::isa<llvm::DISubroutineType>(base)) return true;
  }
  return hasRequiredObjectArguments(function);
}
} // namespace component_link
