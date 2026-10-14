// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Function.h"
#include "llvm/IR/Constants.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/BinaryFormat/Dwarf.h"
namespace ebpfos {
// A bound entry has no executable body until publication. Its dependencies
// are the candidate target set, plus an open edge if discovery is incomplete.
inline llvm::MDNode *binding(const llvm::Function &function) {
  // The StringRef overload interns a missing metadata kind in LLVMContext.
  // Discovery must not change the serialized module merely by asking.
  llvm::SmallVector<llvm::StringRef> names;
  function.getContext().getMDKindNames(names);
  for (unsigned kind=0;kind<names.size();++kind)
    if (names[kind]=="ebpfos.binding") return function.getMetadata(kind);
  return nullptr;
}
inline bool bindingComplete(const llvm::MDNode &record) {
  if (record.getNumOperands()<4) return false;
  auto *flag=llvm::dyn_cast_or_null<llvm::ConstantAsMetadata>(record.getOperand(0));
  auto *complete=flag ? llvm::dyn_cast<llvm::ConstantInt>(flag->getValue()) : nullptr;
  auto *items=llvm::dyn_cast_or_null<llvm::MDNode>(record.getOperand(3));
  if (!complete || !complete->isOne() || !items) return false;
  // Erasing a function can null its ValueAsMetadata reference. That loses
  // a target obligation; it must never leave the old complete bit credible.
  for (auto &item:items->operands()) {
    auto *value=llvm::dyn_cast_or_null<llvm::ValueAsMetadata>(item);
    if (!value || !llvm::isa<llvm::Function>(value->getValue())) return false;
  }
  return true;
}
inline llvm::SmallVector<llvm::Function *> bindingTargets(const llvm::MDNode &record) {
  llvm::SmallVector<llvm::Function *> targets;
  auto *items=record.getNumOperands()>=4 ? llvm::dyn_cast_or_null<llvm::MDNode>(record.getOperand(3)) : nullptr;
  if (!items) return targets;
  for(auto &item:items->operands()) {
    auto *value=llvm::dyn_cast_or_null<llvm::ValueAsMetadata>(item);
    auto *function=value ? llvm::dyn_cast<llvm::Function>(value->getValue()) : nullptr;
    if (function) targets.push_back(function);
  }
  return targets;
}
// A source trampoline denotes the binding, also when passed or stored as a
// function value. Replace its constant users as well as direct calls. The
// entry remains unresolved until its complete target set is published.
inline void replaceBindingReferences(llvm::Function &trampoline,
                                     llvm::Function &entry) {
  trampoline.replaceAllUsesWith(&entry);
}
// HAVE_STATIC_CALL's NULL state is RET/NOP for a void prototype. Preserve
// source key NULL values and argument evaluation; this is compiled code for
// that state, not a replacement value for an ordinary function pointer.
inline void defineNullBindingTarget(llvm::Function &target,
                                    const llvm::Function &signatureSource) {
  auto &context=target.getContext();
  llvm::DIBuilder debug(*target.getParent());
  auto *file=debug.createFile("static_calls", "compiler");
  debug.createCompileUnit(llvm::dwarf::DW_LANG_C,file,
    "eBPFOS static-call NULL state",true,"",0);
  auto *signature=signatureSource.getSubprogram() ? signatureSource.getSubprogram()->getType() : nullptr;
  if(signature)target.setSubprogram(debug.createFunction(file,target.getName(),target.getName(),file,0,
    signature,0,llvm::DINode::FlagPrototyped,llvm::DISubprogram::SPFlagDefinition));
  llvm::IRBuilder<> builder(llvm::BasicBlock::Create(context,"entry",&target));
  if(auto *scope=target.getSubprogram())
    builder.SetCurrentDebugLocation(llvm::DILocation::get(context,0,0,scope));
  builder.CreateRetVoid();
  debug.finalize();
}
// Function values retain the binding's identity rather than the selected
// target's identity. Give that entry a compiled direct-call body; distinct
// bindings selecting the same target must still have distinct addresses.
inline void defineBindingEntry(llvm::Function &entry, llvm::Function &target) {
  if (!entry.isDeclaration()) {
    llvm::SmallVector<std::pair<unsigned,llvm::MDNode *>> metadata;
    entry.getAllMetadata(metadata);
    entry.deleteBody(); // dropAllReferences also clears function metadata.
    for (auto [kind,record]:metadata) entry.setMetadata(kind,record);
  }
  auto &context=entry.getContext();
  llvm::DIBuilder debug(*entry.getParent());
  auto *file=debug.createFile("static_calls", "compiler");
  debug.createCompileUnit(llvm::dwarf::DW_LANG_C,file,
    "eBPFOS static-call binding",true,"",0);
  auto *signature=target.getSubprogram() ? target.getSubprogram()->getType() : nullptr;
  if (signature) {
    auto *scope=debug.createFunction(file,entry.getName(),entry.getName(),file,0,
      signature,0,llvm::DINode::FlagPrototyped,llvm::DISubprogram::SPFlagDefinition);
    entry.setSubprogram(scope);
  }
  llvm::IRBuilder<> builder(llvm::BasicBlock::Create(context,"entry",&entry));
  if (auto *scope=entry.getSubprogram())
    builder.SetCurrentDebugLocation(llvm::DILocation::get(context,0,0,scope));
  llvm::SmallVector<llvm::Value *> arguments;
  for (auto &argument:entry.args()) arguments.push_back(&argument);
  auto *call=builder.CreateCall(&target,arguments);
  call->setCallingConv(entry.getCallingConv());
  // Preserve the source ABI on the forwarding call, without copying native
  // function-body attributes onto generated code.
  llvm::SmallVector<llvm::AttributeSet> parameters;
  for (unsigned i=0;i<entry.arg_size();++i)
    parameters.push_back(entry.getAttributes().getParamAttrs(i));
  call->setAttributes(llvm::AttributeList::get(context,{},
    entry.getAttributes().getRetAttrs(),parameters));
  if (entry.getReturnType()->isVoidTy()) builder.CreateRetVoid();
  else builder.CreateRet(call);
  debug.finalize();
}
}
