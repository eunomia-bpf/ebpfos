// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Support/ErrorHandling.h"

namespace ebpfos {
// Absent metadata preserves the older compiler interface. An explicit empty
// scope disables inserted checks; named entries select changed bodies only.
// This is a compiler policy, never a substitute for verifier admission.
inline bool checkedCompileFunction(const llvm::Function &function) {
  auto *scope=function.getParent()->getNamedMetadata("ebpfos.checked.functions");
  if(!scope)return true;
  for(auto *entry:scope->operands())for(const auto &operand:entry->operands())
    if(auto *name=llvm::dyn_cast<llvm::MDString>(operand.get()))
      if(name->getString()==function.getName())return true;
  return false;
}
struct CheckedCompileScope : llvm::PassInfoMixin<CheckedCompileScope> {
  std::string changedName;
  explicit CheckedCompileScope(llvm::StringRef value):changedName(value.str()) {}
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &) {
    if(!changedName.empty()) {
      auto *function=module.getFunction(changedName);
      if(!function || function->isDeclaration())
        llvm::report_fatal_error("checked compile scope requires a defined changed function");
    }
    if(auto *previous=module.getNamedMetadata("ebpfos.checked.task_fault_functions"))
      module.eraseNamedMetadata(previous);
    if(auto *previous=module.getNamedMetadata("ebpfos.checked.callback_fault_functions"))
      module.eraseNamedMetadata(previous);
    if(auto *previous=module.getNamedMetadata("ebpfos.checked.file_fault_functions"))
      module.eraseNamedMetadata(previous);
    if(auto *previous=module.getNamedMetadata("ebpfos.checked.functions"))
      module.eraseNamedMetadata(previous);
    auto *scope=module.getOrInsertNamedMetadata("ebpfos.checked.functions");
    llvm::SmallVector<llvm::Metadata *,1> names;
    if(!changedName.empty())names.push_back(llvm::MDString::get(module.getContext(),changedName));
    scope->addOperand(llvm::MDNode::get(module.getContext(),names));
    return llvm::PreservedAnalyses::none();
  }
};
// Task rollback can replace a compiler failure exit only at an effect-free
// entry. Otherwise an early return could abandon a lock/reference or retain
// partial writes. Source compatibility and actual task binding remain separate.
inline bool checkedTaskFaultFunction(const llvm::Function &function) {
  auto *scope=function.getParent()->getNamedMetadata("ebpfos.checked.task_fault_functions");
  if(!scope)return false;
  for(auto *entry:scope->operands())for(const auto &operand:entry->operands())
    if(auto *name=llvm::dyn_cast<llvm::MDString>(operand.get()))
      if(name->getString()==function.getName())return true;
  return false;
}
inline bool checkedCallbackFaultFunction(const llvm::Function &function) {
  auto *scope=function.getParent()->getNamedMetadata("ebpfos.checked.callback_fault_functions");
  if(!scope)return false;
  for(auto *entry:scope->operands())for(const auto &operand:entry->operands())
    if(auto *name=llvm::dyn_cast<llvm::MDString>(operand.get()))
      if(name->getString()==function.getName())return true;
  return false;
}
inline bool checkedFileFaultFunction(const llvm::Function &function) {
  auto *scope=function.getParent()->getNamedMetadata("ebpfos.checked.file_fault_functions");
  if(!scope)return false;
  for(auto *entry:scope->operands())for(const auto &operand:entry->operands())
    if(auto *name=llvm::dyn_cast<llvm::MDString>(operand.get()))
      if(name->getString()==function.getName())return true;
  return false;
}
struct CheckedTaskFaultScope : llvm::PassInfoMixin<CheckedTaskFaultScope> {
  std::string changedName;
  // A callback returns the error to its ordinary caller. A supervising
  // runtime owns revocation; this mode never revokes the calling task.
  bool callback;
  bool file;
  explicit CheckedTaskFaultScope(llvm::StringRef value,bool callback=false,bool file=false):changedName(value.str()),callback(callback),file(file) {}
  llvm::PreservedAnalyses run(llvm::Module &module,llvm::ModuleAnalysisManager &analyses) {
    using namespace llvm;
    auto *function=module.getFunction(changedName);
    if(changedName.empty() || !function || function->isDeclaration() ||
        !(function->getReturnType()->isIntegerTy(32) || function->getReturnType()->isIntegerTy(64)))
      report_fatal_error("task fault scope requires one integer-returning changed entry");
    for(auto &instruction:instructions(function)) {
      if(isa<DbgInfoIntrinsic>(instruction))continue;
      if(instruction.mayReadOrWriteMemory() || instruction.mayHaveSideEffects() ||
          isa<CallBase>(instruction) || isa<AllocaInst>(instruction))
        report_fatal_error("task fault scope cannot abandon source memory or call effects");
    }
    if(file && (function->arg_empty() || !function->getArg(0)->getType()->isPointerTy() ||
        function->getArg(0)->getType()->getPointerAddressSpace()))
      report_fatal_error("file fault scope requires a native file pointer as argument zero");
    CheckedCompileScope(changedName).run(module,analyses);
    module.getOrInsertNamedMetadata(file ? "ebpfos.checked.file_fault_functions" : callback ? "ebpfos.checked.callback_fault_functions" :
        "ebpfos.checked.task_fault_functions")->addOperand(
      MDNode::get(module.getContext(),MDString::get(module.getContext(),changedName)));
    return PreservedAnalyses::none();
  }
};

}
