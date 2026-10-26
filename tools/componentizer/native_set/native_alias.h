// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/GlobalAlias.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Function.h>
namespace ebpfos::native_set {
// Inspect a direct, identically typed C alias without resolving interposition.
// Taking source addresses may retain a weak fallback; binding or renaming it
// still requires the non-interposable public alias below.
inline llvm::Function *nativeAliasDefinition(llvm::GlobalAlias &alias) {
 using namespace llvm;
 auto *function=dyn_cast<Function>(alias.getAliasee());
 if(!function ||
    function->isDeclaration() || alias.getValueType()!=function->getFunctionType() ||
    alias.getAddressSpace()!=function->getAddressSpace() || function->isVarArg() ||
    function->getCallingConv()!=CallingConv::C)return nullptr;
 for(auto &argument:function->args())
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
      Attribute::Preallocated,Attribute::InReg,Attribute::Nest,Attribute::SwiftSelf,
      Attribute::SwiftError,Attribute::SwiftAsync})if(argument.hasAttribute(kind))return nullptr;
 return function;
}
// Refuse weak/interposable aliases when selecting a callable binding.
inline llvm::Function *nativeAliasTarget(llvm::GlobalAlias &alias) {
 if(!alias.hasExternalLinkage() || alias.isInterposable())return nullptr;
 return nativeAliasDefinition(alias);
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
