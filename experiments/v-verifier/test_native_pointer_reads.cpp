// SPDX-License-Identifier: GPL-2.0-only
#include "native_pointer_reads.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
  if(argc!=4 && argc!=5)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 2;
  if(StringRef(argv[2])=="--native") {
    if(argc!=5)return 2;
    for(Function &function:*module)if(!function.isDeclaration())function.setName(StringRef(argv[3])+function.getName());
    for(GlobalVariable &global:module->globals())if(global.hasInitializer())global.setName(StringRef(argv[3])+global.getName());
    std::error_code ec;raw_fd_ostream out(argv[4],ec);
    if(ec || verifyModule(*module,&errs()))return 2;
    WriteBitcodeToFile(*module,out);return 0;
  }
  if(StringRef(argv[2])=="--null-join") {
    auto *function=module->getFunction("merge_select");bool changed=false;
    for(Instruction &instruction:instructions(function))if(auto *select=dyn_cast<SelectInst>(&instruction))
      if(select->getType()->isPointerTy()) {
        select->setFalseValue(ConstantPointerNull::get(cast<PointerType>(select->getType())));changed=true;
      }
    std::error_code ec;raw_fd_ostream out(argv[3],ec);
    if(!changed || ec || verifyModule(*module,&errs()))return 2;
    WriteBitcodeToFile(*module,out);return 0;
  }
  if(StringRef(argv[2])=="--codegen") {
    // The original atomic is checked below, but LLVM18 cannot select it.
    // Remove only this fixture function from both codegen copies.
    if(auto *atomic=module->getFunction("atomic"))atomic->eraseFromParent();
    std::error_code error;raw_fd_ostream out(argv[3],error);
    if(error || verifyModule(*module,&errs()))return 2;
    WriteBitcodeToFile(*module,out);return 0;
  }
  ebpfos::BTF native(argv[2]);if(!native.data)return 2;
  unsigned calls=0;
  for(Function &function:*module)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<CallInst>(&instruction))if(call->getCalledFunction() &&
        call->getCalledFunction()->getName()=="bpf_rdonly_cast") {
      auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));
      if(!id || native.name(id->getZExtValue())!="child" || !btf_is_struct(native.type(id->getZExtValue())))return 1;
      auto *load=dyn_cast<LoadInst>(call->getArgOperand(0));
      auto *join=call->getArgOperand(0);
      if(!load && !isa<PHINode>(join) && !isa<SelectInst>(join) && !isa<IntToPtrInst>(join))return 1;
      if(load && load->isAtomic())return 1;
      StringRef name=function.getName();
      if(name=="load_union" || name=="load_negative" || name=="load_component" ||
          name=="scalar" || name=="variable" || name=="parent" || name=="bad_parent" || name=="atomic" ||
          name=="merge_unknown" || name=="merge_conflict" ||
          name=="merge_offset" || name=="merge_loop")return 1;
      ++calls;
    }
  auto *atomic=module->getFunction("atomic");bool retained=false;
  if(!atomic)return 1;
  for(Instruction &instruction:instructions(atomic))if(auto *load=dyn_cast<LoadInst>(&instruction))retained |= load->isAtomic();
  for(StringRef name:{"follow","guarded","merge_select","merge_phi","merge_integer"}) {
    auto *function=module->getFunction(name);bool comparison=false;
    if(!function)return 1;
    for(Instruction &instruction:instructions(function))if(auto *cmp=dyn_cast<ICmpInst>(&instruction)) {
      auto *original=dyn_cast<LoadInst>(cmp->getOperand(0));
      if(name.startswith("merge_")) {
        if(isa<CallInst>(cmp->getOperand(0)))return 1;
      } else if(!original || !isa<ConstantPointerNull>(cmp->getOperand(1)))return 1;
      comparison=true;
    }
    if(!comparison)return 1;
  }
  return retained && calls==unsigned(std::atoi(argv[3])) ? 0 : 1;
}
