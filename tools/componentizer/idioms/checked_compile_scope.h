// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Module.h"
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
    if(auto *previous=module.getNamedMetadata("ebpfos.checked.functions"))
      module.eraseNamedMetadata(previous);
    auto *scope=module.getOrInsertNamedMetadata("ebpfos.checked.functions");
    llvm::SmallVector<llvm::Metadata *,1> names;
    if(!changedName.empty())names.push_back(llvm::MDString::get(module.getContext(),changedName));
    scope->addOperand(llvm::MDNode::get(module.getContext(),names));
    return llvm::PreservedAnalyses::none();
  }
};
}
