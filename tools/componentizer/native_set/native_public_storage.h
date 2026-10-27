// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_data.h"
#include "object_formals.h"

namespace ebpfos::native_set {
// An ordinary export names the original C allocation. Records, unions and
// per-CPU sections retain their normal Kbuild relocation handling.
inline bool nativePublicData(llvm::GlobalVariable &global) {
 auto *source=nativeDataSource(global);
 return source && source->getName()==global.getName() &&
  !global.isDeclaration() && global.hasExternalLinkage() &&
  !global.isInterposable() && !global.isThreadLocal() &&
  !global.getAddressSpace() && !global.isExternallyInitialized() &&
  global.getValueType()->isSized();
}

// The existing complete physical and C type checks, independent of values.
inline bool sameNativePublicDataStorage(llvm::GlobalVariable &source,llvm::GlobalVariable &original) {
 if(!nativePublicData(source)||!nativePublicData(original)||
    source.getName()!=original.getName()||
    source.getParent()->getDataLayoutStr()!=original.getParent()->getDataLayoutStr()||
    source.isConstant()!=original.isConstant()||source.getAlign()!=original.getAlign()||
    source.getSection()!=original.getSection()||
    !sameObjectStorage(source.getValueType(),original.getValueType(),source.getParent()->getDataLayout()))return false;
 std::set<std::pair<llvm::DIType *,llvm::DIType *>> seen;
 return component_link::sameSourceType(nativeDataSource(source)->getType(),
     nativeDataSource(original)->getType(),seen,true,true);
}
} // namespace ebpfos::native_set
