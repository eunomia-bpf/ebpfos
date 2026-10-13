// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../indirect_calls/asm_memory_effects.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"

namespace ebpfos::native_set {
// Retained bodies describe the actual imported native operation. This proof
// is used only by callback-storage analysis; it changes no LLVM attributes.
class NativeMemoryEffects {
  llvm::LLVMContext context;
  std::unique_ptr<llvm::Module> provider;
  static bool sameType(llvm::Type *left, llvm::Type *right) {
    if(left->isVoidTy())return right->isVoidTy();
    if(left->isIntegerTy())return right->isIntegerTy(left->getIntegerBitWidth());
    if(left->isPointerTy())return right->isPointerTy() &&
        left->getPointerAddressSpace()==right->getPointerAddressSpace();
    return false;
  }
public:
  explicit NativeMemoryEffects(const char *image) {
    llvm::SmallString<256> path(image);llvm::sys::path::remove_filename(path);
    llvm::sys::path::append(path,"kernel","ebpfos","native_inline.o");
    if(!llvm::sys::fs::exists(path))return;
    llvm::SMDiagnostic diagnostic;
    provider=llvm::parseIRFile(path,diagnostic,context);
    if(provider && (llvm::Triple(provider->getTargetTriple()).getArch()!=llvm::Triple::x86_64 ||
        !provider->getModuleInlineAsm().empty()))provider.reset();
  }
  bool addressableMemoryFree(llvm::StringRef name,llvm::FunctionType *signature) {
    using namespace llvm;
    auto *body=provider ? provider->getFunction(name) : nullptr;
    if(!body || body->isDeclaration() || body->isVarArg() || signature->isVarArg() ||
        body->arg_size()!=signature->getNumParams() ||
        !sameType(body->getReturnType(),signature->getReturnType()))return false;
    for(Argument &argument:body->args())
      if(!sameType(argument.getType(),signature->getParamType(argument.getArgNo())))return false;
    for(Instruction &instruction:instructions(body)) {
      if(isa<DbgInfoIntrinsic>(instruction))continue;
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(!call->isInlineAsm())return false;
        auto effects=ebpfos::assemblyMemoryEffects(*call);
        if(!effects || effects->reads || effects->writes || effects->unknownReads ||
            effects->unknownWrites || effects->requiresNoRedZone || !effects->accesses.empty())return false;
      } else if(instruction.mayReadOrWriteMemory())return false;
    }
    return true;
  }
};
} // namespace ebpfos::native_set
