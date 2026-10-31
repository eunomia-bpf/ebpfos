// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "call_witness.h"
#include "declarations.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/DebugInfoMetadata.h"

namespace ebpfos::native_set {
inline bool sleepableRegistration(const Row &row) {
  llvm::SmallVector<llvm::StringRef,8> flags;
  if(row.arguments.empty())return false;
  llvm::StringRef(row.arguments.back()).split(flags,'|');
  for(auto flag:flags) {
    flag=flag.trim();uint64_t bits;
    if(flag=="KF_SLEEPABLE" || (!flag.getAsInteger(0,bits) && (bits & (1ULL<<5))))return true;
  }
  return false;
}

// These are entry preconditions only. A positive stock registration can
// require a task context before the ordinary verifier checks the call. It
// grants no argument, result, memory, reference or RCU capability.
inline std::map<llvm::Function *,std::set<std::string>> compiledSleepableContexts(
    llvm::Module &module,const std::set<std::string> &sleepableNames) {
  using namespace llvm;
  std::map<Function *,std::set<std::string>> required;
  for(Function &function:module) {
    auto own=ebpfos::nativeEssentialName(function.getName());
    if(!function.isDeclaration() && sleepableNames.count(own.str()))
      required[&function].insert(own.str());
    if(auto *scope=function.getSubprogram();scope && scope->getAnnotations())
      for(const auto &operand:scope->getAnnotations()->operands()) {
        auto *tuple=dyn_cast_or_null<MDTuple>(operand.get());
        if(!tuple || tuple->getNumOperands()!=2)continue;
        auto *kind=dyn_cast<MDString>(tuple->getOperand(0));
        auto *value=dyn_cast<MDString>(tuple->getOperand(1));
        if(!kind || !value || kind->getString()!="btf_decl_tag")continue;
        auto name=value->getString();
        if(name.consume_front("component.target/") && sleepableNames.count(name.str()))
          required[&function].insert(name.str());
      }
    for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        std::string name;
        if(auto *record=nativeCallBinding(*call))
          name=cast<MDString>(record->getOperand(1))->getString().str();
        // A registered native import can require a calling context before
        // source-call evidence is available. This grants no body summary;
        // the kernel still resolves its identity, ABI and operand contracts.
        else if(auto *callee=call->getCalledFunction();callee && callee->isDeclaration() &&
            callee->getSection()==".ksyms" && !callee->getMetadata("ebpfos.native.entry") &&
            !call->getMetadata("ebpfos.native.entry") &&
            !call->getFnAttr("ebpfos.native.call").isValid())
          name=ebpfos::nativeEssentialName(callee->getName()).str();
        if(sleepableNames.count(name))required[&function].insert(name);
      }
  }
  bool changed=true;
  while(changed) {
    changed=false;
    for(Function &function:module)for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction))
        if(auto *callee=call->getCalledFunction();callee && required.count(callee))
          for(const auto &name:required[callee])changed |= required[&function].insert(name).second;
  }
  return required;
}
}
