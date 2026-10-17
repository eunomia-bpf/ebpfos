// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <string>

namespace ebpfos::native_set {
// Reserve an entry instruction without adding function tracing. LLVM's two
// attributes count padding AFTER and BEFORE the symbol independently. Kernel
// call padding before the symbol must remain intact.
inline std::string reserveNativeEntryPadding(llvm::Function &function) {
  using namespace llvm;
  auto &module=*function.getParent();
  if(!StringRef(module.getTargetTriple()).starts_with("x86_64") ||
     module.getDataLayout().getPointerSizeInBits()!=64)return "native_architecture";
  if(function.isDeclaration() || function.isIntrinsic())return "native_definition";
  if(function.getCallingConv()!=CallingConv::C || function.getAddressSpace())return "native_calling_convention";
  if(function.isWeakForLinker() || function.hasAvailableExternallyLinkage())return "replaceable_definition";
  if(function.hasFnAttribute(Attribute::Naked))return "naked_body";
  auto section=function.getSection();
  if(section.starts_with(".noinstr") || section.starts_with(".entry") ||
     section.starts_with(".head") || section.starts_with(".init"))return "native_entry_context";
  auto padding=function.getFnAttribute("patchable-function-entry");
  if(padding.isStringAttribute()) {
    unsigned bytes=0;
    if(padding.getValueAsString().getAsInteger(10,bytes) || (bytes && bytes!=5))
      return "existing_entry_padding";
  }
  function.addFnAttr("patchable-function-entry","5");
  return {};
}
// A reservation is metadata, not permission to invoke a BPF entry. The L1
// consumer must still validate actual instructions, ABI, context and ownership.
inline bool publishNativeEntryReservations(llvm::Module &module,
                                           llvm::ArrayRef<llvm::Function *> functions) {
  using namespace llvm;
  for(auto name:{"ebpfos_native_entry_functions","ebpfos_native_entry_function_count",
                 "__ebpfos_native_entry_storage"})if(module.getNamedValue(name))return false;
  auto &context=module.getContext();auto *pointer=PointerType::getUnqual(context);
  SmallVector<Constant *,64> addresses;SmallPtrSet<Function *,32> seen;
  for(auto *function:functions) {
    if(!function || function->getParent()!=&module || !seen.insert(function).second)return false;
    auto padding=function->getFnAttribute("patchable-function-entry");
    if(!padding.isStringAttribute() || padding.getValueAsString()!="5" ||
       !reserveNativeEntryPadding(*function).empty())return false;
    addresses.push_back(function);
  }
  if(addresses.empty())return false;
  auto *array=ArrayType::get(pointer,addresses.size());
  auto *storage=new GlobalVariable(module,array,true,GlobalValue::PrivateLinkage,
    ConstantArray::get(array,addresses),"__ebpfos_native_entry_storage");
  auto *table=new GlobalVariable(module,pointer,true,GlobalValue::ExternalLinkage,storage,
    "ebpfos_native_entry_functions");
  auto *count=new GlobalVariable(module,Type::getInt32Ty(context),true,GlobalValue::ExternalLinkage,
    ConstantInt::get(Type::getInt32Ty(context),addresses.size()),"ebpfos_native_entry_function_count");
  appendToCompilerUsed(module,{table,count});return true;
}
}
