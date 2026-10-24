// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/GlobalAlias.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Function.h>
namespace ebpfos::native_set {
// An external C alias pins the underlying source definition's physical ABI.
// Refuse casts, weak/interposable aliases, chains and hidden argument ABIs.
inline llvm::Function *nativeAliasTarget(llvm::GlobalAlias &alias) {
 using namespace llvm;
 auto *function=dyn_cast<Function>(alias.getAliasee());
 if(!alias.hasExternalLinkage() || alias.isInterposable() || !function ||
    function->isDeclaration() || alias.getValueType()!=function->getFunctionType() ||
    alias.getAddressSpace()!=function->getAddressSpace() || function->isVarArg() ||
    function->getCallingConv()!=CallingConv::C)return nullptr;
 for(auto &argument:function->args())
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
      Attribute::Preallocated,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,
      Attribute::SwiftError,Attribute::SwiftAsync})if(argument.hasAttribute(kind))return nullptr;
 return function;
}
inline llvm::Function *materializeNativeAlias(llvm::Module &module,llvm::StringRef name) {
 auto *alias=module.getNamedAlias(name);if(!alias)return nullptr;
 auto *function=nativeAliasTarget(*alias);if(!function)return nullptr;
 std::string symbol=name.str();auto visibility=alias->getVisibility();
 alias->replaceAllUsesWith(function);alias->eraseFromParent();
 function->setName(symbol);function->setLinkage(llvm::GlobalValue::ExternalLinkage);
 function->setVisibility(visibility);function->setDSOLocal(true);
 return function;
}
}
