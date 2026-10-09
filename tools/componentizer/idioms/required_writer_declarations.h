// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Instructions.h"
#include "llvm/IR/DebugInfoMetadata.h"

namespace ebpfos {
// Extraction retains required writable extents, even when the original
// callee's source signature and body live in another unit. These describe
// incoming objects, not callee effects or LLVM optimizer facts. The real
// callee and every call still require independent stock verification.
inline uint64_t requiredWriterDeclarationExtent(llvm::CallBase &call,
                                                llvm::Use &use) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  if(!call.isArgOperand(&use) || call.hasOperandBundles() || !callee ||
      !callee->isDeclaration() || callee->isInterposable() || callee->isVarArg())return 0;
  unsigned index=call.getArgOperandNo(&use);
  if(index>=callee->arg_size())return 0;
  auto *formal=callee->getArg(index);
  if(!formal->getType()->isPointerTy() || formal->getType()->getPointerAddressSpace() ||
      formal->hasByValAttr() || formal->hasInAllocaAttr() || formal->hasPreallocatedAttr())return 0;
  uint64_t extent=0;
  for(StringRef name:{"ebpfos.scalar.writer.extent","ebpfos.record.writer.extent"}) {
    auto contract=callee->getAttributes().getParamAttr(index,name);
    if(!contract.isStringAttribute())continue;
    uint64_t bytes=0;
    if(contract.getValueAsString().getAsInteger(10,bytes) || !bytes ||
        (extent && extent!=bytes))return 0;
    extent=bytes;
  }
  return extent;
}
// Declarations have no local parameter variables. Recover the logical source
// prototype preserved by extraction from the independently checked body.
inline llvm::DIType *declarationArgumentSource(llvm::CallBase &call,llvm::Use &use) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  if(!callee || !callee->isDeclaration() || !call.isArgOperand(&use) ||
      call.getArgOperandNo(&use)>=callee->arg_size())return nullptr;
  auto *scope=callee->getSubprogram();
  auto *signature=scope ? scope->getType() : nullptr;
  if(auto *original=callee->getMetadata("ebpfos.source.value-abi")) {
    if(original->getNumOperands()!=1)return nullptr;
    signature=dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
  }
  if(!signature || signature->getTypeArray().size()!=callee->arg_size()+1)return nullptr;
  return dyn_cast_or_null<DIType>(signature->getTypeArray()[call.getArgOperandNo(&use)+1]);
}
// A writable requirement alone cannot reinterpret a mixed source record.
inline llvm::DIType *requiredWriterDeclarationSource(llvm::CallBase &call,
                                                     llvm::Use &use) {
  return requiredWriterDeclarationExtent(call,use) ? declarationArgumentSource(call,use) : nullptr;
}
} // namespace ebpfos
