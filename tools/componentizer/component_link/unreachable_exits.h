// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "../native_set/declarations.h"
#include "../plan/koperation_result.h"
#include <cstdlib>
#include <optional>

namespace component_link {
// The current native list supplies registration flags, not a source noreturn
// attribute. Unknown flag aliases cannot establish a returning registration.
inline std::optional<bool> registeredTerminal(llvm::Function &callee,
    const ebpfos::native_set::List *registry) {
  using namespace llvm;
  if(!registry)return std::nullopt;
  StringRef name=callee.getName();
  SmallVector<std::pair<unsigned,MDNode *>,4> metadata;
  callee.getAllMetadata(metadata);SmallVector<StringRef,32> names;
  callee.getContext().getMDKindNames(names);
  for(auto [kind,record]:metadata)if(names[kind]=="ebpfos.native.entry") {
    auto *native=record->getNumOperands()==4 ? dyn_cast<MDString>(record->getOperand(1)):nullptr;
    if(!native)return std::nullopt;
    name=native->getString();
  }
  auto found=registry->entries.find(name.str());
  if(found==registry->entries.end())return std::nullopt;
  SmallVector<StringRef,8> parts;StringRef(found->second.arguments.back()).split(parts,'|');
  bool terminal=false;
  for(StringRef part:parts) {
    part=part.trim();uint64_t number;
    if(!part.getAsInteger(0,number)) {terminal|=number & (1ULL<<17);continue;}
    if(part=="KF_NORETURN") {terminal=true;continue;}
    // Unknown flag aliases cannot establish a returning registration.
    if(part!="KF_ACQUIRE" && part!="KF_RELEASE" && part!="KF_RET_NULL" &&
        part!="KF_KPTR_GET" && part!="KF_TRUSTED_ARGS" && part!="KF_SLEEPABLE" &&
        part!="KF_DESTRUCTIVE" && part!="KF_RCU" && part!="KF_ITER_NEW" &&
        part!="KF_ITER_NEXT" && part!="KF_ITER_DESTROY" && part!="KF_RCU_PROTECTED" &&
        part!="KF_FASTCALL" && part!="KF_ARENA_RET" && part!="KF_ARENA_ARG1" &&
        part!="KF_ARENA_ARG2" && part!="KF_IMPLICIT_ARGS")return std::nullopt;
  }
  return terminal;
}

// An ordinary call may be source-noreturn without terminating the verifier's
// path. LLVM unreachable has no defined continuation: a zero return there
// changes no defined source execution and leaves the call intact. Registered
// terminals and marked operations stay terminal. Run this after source
// analysis/optimization; otherwise noreturn can erase the materialized exit.
inline unsigned materializeUnreachableExits(llvm::Module &module) {
  using namespace llvm;
  bool needed=false;
  for(Function &function:module)for(BasicBlock &block:function)
    needed |= isa<UnreachableInst>(block.getTerminator());
  if(!needed)return 0;
  std::optional<ebpfos::native_set::List> registry;
  if(const char *path=std::getenv("EBPFOS_NATIVE_SET"))registry=ebpfos::native_set::read(path);
  SmallPtrSet<Function *,8> protectedFunctions;
  SmallPtrSet<BasicBlock *,8> protectedBlocks;
  // A real terminal has no successor in the verifier. Preserve its block,
  // including call sites of compiled forwarders. Sibling branches may still
  // have ordinary source-unreachable continuations. A source noreturn flag
  // without registration information does not establish a verifier terminal.
  for(Function &function:module)for(BasicBlock &block:function) {
    if(!isa<UnreachableInst>(block.getTerminator()))continue;
    for(Instruction &instruction:block)if(auto *call=dyn_cast<CallBase>(&instruction)) {
      auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
      bool operation=call->hasFnAttr("ebpfos.koperation.func") ||
          ebpfos::existingKoperationMetadata(*call,"ebpfos.koperation.func");
      // Returning operations do not make a later ordinary source-noreturn
      // call terminal. The terminal producer explicitly retains noreturn.
      bool protect=operation && call->doesNotReturn();
      if(callee && callee->isDeclaration() && !callee->isIntrinsic()) {
        auto terminal=registeredTerminal(*callee,registry ? &*registry:nullptr);
        protect |= terminal && *terminal;
      } else if(!callee || callee->isIntrinsic()) {
        protect |= call->doesNotReturn();
      }
      if(protect) {
        protectedBlocks.insert(&block);
        protectedFunctions.insert(&function);
      }
    }
  }
  bool changed=true;
  while(changed) {
    changed=false;
    for(Function &function:module)for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
        if(callee && protectedFunctions.contains(callee)) {
          protectedBlocks.insert(instruction.getParent());
          changed |= protectedFunctions.insert(&function).second;
        }
      }
  }
  SmallVector<UnreachableInst *,8> ends;
  SmallPtrSet<Function *,8> relaxed;
  SmallVector<CallBase *,8> calls;
  for(Function &function:module) {
    Type *result=function.getReturnType();
    if(!result->isVoidTy() && !result->isPointerTy() &&
        (!result->isIntegerTy() || result->getIntegerBitWidth()>64))continue;
    for(BasicBlock &block:function) {
      auto *end=dyn_cast<UnreachableInst>(block.getTerminator());
      // A terminal on one branch does not protect unrelated unreachable
      // source paths. Keep the terminal and its forwarder call sites intact.
      if(!end || block.isEHPad() || protectedBlocks.contains(&block))continue;
      ends.push_back(end);relaxed.insert(&function);
      for(Instruction &instruction:block)
        if(auto *call=dyn_cast<CallBase>(&instruction);call && call->doesNotReturn()) {
          calls.push_back(call);
          auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
          if(callee && !callee->isIntrinsic())relaxed.insert(callee);
        }
    }
  }
  if(ends.empty())return 0;
  for(Function *function:relaxed)function->removeFnAttr(Attribute::NoReturn);
  for(CallBase *call:calls)call->removeFnAttr(Attribute::NoReturn);
  for(Function &function:module)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<CallBase>(&instruction)) {
      auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
      if(callee && relaxed.contains(callee))call->removeFnAttr(Attribute::NoReturn);
    }
  for(UnreachableInst *end:ends) {
    IRBuilder<> builder(end);builder.SetCurrentDebugLocation(end->getDebugLoc());
    Type *result=end->getFunction()->getReturnType();
    if(result->isVoidTy())builder.CreateRetVoid();
    else builder.CreateRet(Constant::getNullValue(result));
    end->eraseFromParent();
  }
  return ends.size();
}
} // namespace component_link
