// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_data.h"
#include "object_formals.h"
#include "native_public_initializer.h"

namespace ebpfos::native_set {
// An ordinary export names the original C allocation. It neither copies nor
// renames storage, so records, unions and per-CPU sections use normal Kbuild
// relocation handling rather than the narrower private-data alias contract.
inline bool nativePublicData(llvm::GlobalVariable &global) {
 auto *source=nativeDataSource(global);
 return source && source->getName()==global.getName() &&
  !global.isDeclaration() && global.hasExternalLinkage() &&
  !global.isInterposable() && !global.isThreadLocal() &&
  !global.getAddressSpace() && !global.isExternallyInitialized() &&
  global.getValueType()->isSized();
}

// Import an existing ordinary definition before optimization. This compares
// both physical storage and the complete C type, including union alternatives,
// bitfields and opaque-pointer pointees. It grants no new memory authority.
inline bool sameNativePublicData(llvm::GlobalVariable &source,llvm::GlobalVariable &original) {
 if(!nativePublicData(source)||!nativePublicData(original)||
    source.getName()!=original.getName()||
    source.getParent()->getDataLayoutStr()!=original.getParent()->getDataLayoutStr()||
    source.isConstant()!=original.isConstant()||source.getAlign()!=original.getAlign()||
    source.getSection()!=original.getSection()||
    !sameObjectStorage(source.getValueType(),original.getValueType(),source.getParent()->getDataLayout()))return false;
 std::set<std::pair<llvm::DIType *,llvm::DIType *>> seen;
 if(!component_link::sameSourceType(nativeDataSource(source)->getType(),
     nativeDataSource(original)->getType(),seen,true,true))return false;
 return !source.isConstant()||sameNativePublicConstant(source.getInitializer(),original.getInitializer(),source,original);
}

// The configured archive maps this real C definition to its owning source
// unit. A same-file public function is only a source-unit selector, never a
// replacement for the global or a permission to clone its initializer.
inline llvm::Function *nativePublicDataOwner(llvm::GlobalVariable &declaration,
 llvm::Module &original,const std::set<std::string> &nativeFunctions) {
 auto *global=original.getGlobalVariable(declaration.getName());
 if(!global || !nativePublicData(*global) ||
    declaration.getAddressSpace()!=global->getAddressSpace() ||
    declaration.isThreadLocal()!=global->isThreadLocal() ||
    declaration.isConstant()!=global->isConstant() ||
    declaration.getParent()->getDataLayoutStr()!=original.getDataLayoutStr() ||
    !sameObjectStorage(declaration.getValueType(),global->getValueType(),original.getDataLayout()))return nullptr;
 auto *file=nativeDataSource(*global)->getFile();
 llvm::Function *owner=nullptr;
 for(auto &function:original) {
  auto *scope=function.getSubprogram();
  if(function.isDeclaration() || !function.hasExternalLinkage() ||
     function.isInterposable() || !scope || !scope->getFile() ||
     scope->getName()!=function.getName() || !nativeFunctions.count(function.getName().str()) ||
     scope->getFile()->getFilename()!=file->getFilename() ||
     scope->getFile()->getDirectory()!=file->getDirectory())continue;
  if(!owner || function.getName()<owner->getName())owner=&function;
 }
 return owner;
}
} // namespace ebpfos::native_set
