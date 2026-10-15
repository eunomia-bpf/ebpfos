// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"

namespace ebpfos::native_set {
// BTF ID assembly does not expose a function address to native LTO. Retain
// every declared definition's address independently of whether an ordinary
// checked callback may call it. This preserves ABI liveness, not permission.
inline unsigned nativeBoundaryAddresses(llvm::Module &module,const List &list) {
  using namespace llvm;
  SmallVector<Constant *> addresses;std::set<StringRef> sourceNames;std::set<std::string> declared;
  // Inline providers are emitted by native_inline.c in their own C unit.
  // Retaining header copies here would create several distinct ELF starts
  // with the same public BTF spelling.
  for(auto &[name,row]:list.entries)if(row.macro!="NATIVE_INLINE_FUNCTION")declared.insert(name);
  for(auto &name:declared)
    if(auto *function=module.getFunction(name);function && !function->isDeclaration())
      if(auto *scope=function->getSubprogram())sourceNames.insert(scope->getName());
  // A header-local function may have several LLVM-uniquified copies. The BTF
  // encoder compares their source descriptions; retain the complete family.
  // Source-name matching here only inhibits ABI specialization, never binds
  // a symbol or grants permission to call any of these additional addresses.
  for(auto &function:module)
    if(!function.isDeclaration() && (declared.count(function.getName().str()) ||
       (function.getSubprogram() && sourceNames.count(function.getSubprogram()->getName()))))
      addresses.push_back(&function);
  if(addresses.empty())return 0;
  auto *array=ArrayType::get(PointerType::getUnqual(module.getContext()),addresses.size());
  auto *storage=new GlobalVariable(module,array,true,GlobalValue::PrivateLinkage,
    ConstantArray::get(array,addresses),"__ebpfos_registered_native_storage");
  appendToCompilerUsed(module,{storage});
  return addresses.size();
}
} // namespace ebpfos::native_set
