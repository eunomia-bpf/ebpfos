// SPDX-License-Identifier: GPL-2.0-only
#include "finite_symbol_results.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
int main(int argc,char **argv) {
  if(argc!=3 && argc!=4)return 1;
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);
  if(!module) {error.print(argv[0],llvm::errs());return 1;}
  if(argc==3)llvm::errs()<<"changed="<<ebpfos::lowerFiniteSymbolResults(*module)<<'\n';
  else {
    llvm::StringRef mode(argv[3]);
    if(mode!="--restore-native" && mode!="--restore-inline")return 1;
    llvm::SmallVector<llvm::Function *,16> functions;
    for(llvm::Function &f:*module)functions.push_back(&f);
    unsigned restored=0;
    for(auto *f:functions)if(auto *next=ebpfos::restoreSingleSymbolResult(*f)) {
      ++restored;
      // Diagnostic execution of the restored C body uses ordinary inlining;
      // no control body is registered as a native kfunc.
      if(mode=="--restore-inline" && !next->isDeclaration()) {
        llvm::SmallVector<llvm::CallInst *,8> calls;
        for(llvm::User *user:next->users())calls.push_back(llvm::cast<llvm::CallInst>(user));
        for(auto *call:calls) {
          llvm::InlineFunctionInfo info;
          if(!llvm::InlineFunction(*call,info).isSuccess())return 4;
        }
        if(next->use_empty() && next->hasLocalLinkage())next->eraseFromParent();
      }
    }
    llvm::outs()<<"restored="<<restored<<'\n';
  }
  if(llvm::verifyModule(*module,&llvm::errs()))return 2;
  std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);if(ec)return 3;
  llvm::WriteBitcodeToFile(*module,output);return 0;
}
