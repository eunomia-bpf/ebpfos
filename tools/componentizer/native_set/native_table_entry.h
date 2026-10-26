// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_entry_convention.h"
namespace ebpfos::native_set {
// An actual immutable table keeps a callback's C entry address visible to
// native IPO. Check its complete final ABI and original formal positions;
// reservation padding and constant bodies are independent ways to prepare
// other private entries. This supplies no ownership or shared-state proof.
inline bool tableNativeEntry(const llvm::Function &source,llvm::Module *image) {
 using namespace llvm;
 if (!image || source.getCallingConv()!=CallingConv::C || source.isVarArg() || source.getAddressSpace()) return false;
 auto compatible=[&](Function *native) {
 if (!native || native->getCallingConv()!=CallingConv::C ||
     source.getFunctionType()!=native->getFunctionType() ||
     !NativeEntryConvention::sourceSignature(*native)) return false;
 // LLVM may retain the exported GNU alias as the function's IR name. The
 // same immutable field and original C declaration still identify its body;
 // an unrelated same-prototype method does not establish that identity.
 if (native->getName()!=source.getName()) {
  auto *a=source.getSubprogram(),*b=native->getSubprogram();
  if (!a || !b || a->getName()!=b->getName() || a->getLine()!=b->getLine() ||
      !a->getFile() || !b->getFile() || a->getFile()->getFilename()!=b->getFile()->getFilename()) return false;
 }
 Triple target(source.getParent()->getTargetTriple());
 if (target.getArch()!=Triple::x86_64 || !target.isOSLinux() ||
     source.getParent()->getDataLayout().getPointerSizeInBits()!=64) return false;
 for (auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg}) {
  if (source.hasRetAttribute(kind)!=native->hasRetAttribute(kind)) return false;
  for (unsigned i=0;i<source.arg_size();++i)
   if (source.hasParamAttribute(i,kind)!=native->hasParamAttribute(i,kind)) return false;
 }
 for (auto &argument:source.args())
  for (auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
       Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,
       Attribute::SwiftError,Attribute::SwiftAsync})
   if (argument.hasAttribute(kind)) return false;
 return true;
 };
 // Require the same direct method field in both supplied images. Casts,
 // mutable function-pointer cells and computed addresses confer no contract.
 for (auto &table:source.getParent()->globals()) {
  auto *before=table.isConstant()&&table.hasInitializer()?dyn_cast<ConstantStruct>(table.getInitializer()):nullptr;
  auto *other=image->getGlobalVariable(table.getName(),true);
  auto *after=other&&other->isConstant()&&other->hasInitializer()?dyn_cast<ConstantStruct>(other->getInitializer()):nullptr;
  if (!before || !after || before->getNumOperands()!=after->getNumOperands()) continue;
  for (unsigned i=0;i<before->getNumOperands();++i)
   if (before->getOperand(i)==&source && compatible(dyn_cast<Function>(after->getOperand(i)))) return true;
 }
 return false;
}
}
