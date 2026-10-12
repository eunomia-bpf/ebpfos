// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic entry ABI; retain the original body with explicit test linkage.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  auto *source=module->getFunction("iter_div_u64_rem");
  if(!source||source->isDeclaration())return 4;
  if(StringRef(argv[3])=="native") {
    // Userspace has no kernel function-entry tracing context. This is target
    // instrumentation, not an operation in the original arithmetic body.
    source->removeFnAttr("fentry-call");
  } else {
    auto *entry=module->getFunction("__wk_load_test");
    if(!entry||source->hasLocalLinkage())return 5;
    auto *scope=entry->getSubprogram();entry->deleteBody();entry->setSubprogram(scope);
    IRBuilder<> b(BasicBlock::Create(context,"entry",entry));
    b.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
    auto *frame=entry->getArg(0);
    auto address=[&](unsigned offset){return b.CreateGEP(b.getInt8Ty(),frame,b.getInt64(offset));};
    for(unsigned off=0;off<32;off+=8)
      b.CreateAlignedStore(b.CreateAlignedLoad(b.getInt64Ty(),address(40+off),Align(8)),address(176+off),Align(8));
    auto *output=b.CreateAlloca(b.getInt64Ty());output->setAlignment(Align(8));
    b.CreateAlignedStore(b.getInt64(0x55aa55aa55aa55aaULL),output,Align(8));
    auto *n=b.CreateAlignedLoad(b.getInt64Ty(),address(40),Align(8));
    auto *d=b.CreateAlignedLoad(b.getInt32Ty(),address(48),Align(4));
    if(StringRef(argv[3])=="static-positive") {
      // Test-only caller precondition. The product retains zero's source
      // loop; this diagnostic does not claim independent global admission.
      source->setLinkage(GlobalValue::InternalLinkage);
      auto *positive=BasicBlock::Create(context,"positive",entry);
      auto *zero=BasicBlock::Create(context,"zero",entry);
      b.CreateCondBr(b.CreateICmpNE(d,b.getInt32(0)),positive,zero);
      b.SetInsertPoint(zero);b.CreateRet(b.getInt32(0));
      b.SetInsertPoint(positive);
    }
    auto *answer=b.CreateCall(source,{n,d,output});answer->addFnAttr(Attribute::NoBuiltin);
    b.CreateAlignedStore(b.CreateAlignedLoad(b.getInt64Ty(),output,Align(8)),address(192),Align(8));
    b.CreateRet(answer);
    for(auto it=module->global_begin();it!=module->global_end();) {
      auto &global=*it++;
      if(global.use_empty()&&global.getName().starts_with("__wk_arg_"))global.eraseFromParent();
    }
  }
  if(verifyModule(*module,&errs()))return 6;
  std::error_code errorCode;raw_fd_ostream out(argv[2],errorCode,sys::fs::OF_None);
  if(errorCode)return 7;WriteBitcodeToFile(*module,out);return 0;
}
