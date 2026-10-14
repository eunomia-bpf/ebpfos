// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic condition for using the stock fmod_ret interface as full execution:
// zero would continue into the original native body. No IR is transformed.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Constants.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc,char **argv){
 if(argc!=3)return 2;
 llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 1;}
 auto *f=module->getFunction(argv[2]);
 if(!f || f->isDeclaration() || !f->getReturnType()->isIntegerTy() ||
    f->getReturnType()->getIntegerBitWidth()>64)return 1;
 unsigned count=0;
 for(auto &bb:*f)if(auto *r=llvm::dyn_cast<llvm::ReturnInst>(bb.getTerminator())){
  auto *value=llvm::dyn_cast_or_null<llvm::ConstantInt>(r->getReturnValue());
  if(!value || value->isZero() || !value->getValue().isSignedIntN(32)){
   llvm::errs()<<"return may fall through or change at the tracing ABI\n";return 1;
  }
  llvm::outs()<<"return,"<<value->getSExtValue()<<'\n';++count;
 }
 return count?0:1;
}
