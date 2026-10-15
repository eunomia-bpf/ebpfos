// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls: source calls have identical or distinct alignment facts.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 1;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 2;
 CallInst *site=nullptr;
 for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
  if(call->getCalledFunction() && call->getCalledFunction()->getName()=="mlock_folio_batch")site=call;
 if(!site)return 3;auto *other=cast<CallInst>(site->clone());other->insertBefore(site);
 if(StringRef(argv[2])=="different")other->addParamAttr(0,Attribute::getWithAlignment(c,Align(16)));
 else if(StringRef(argv[2])!="same")return 4;
 if(verifyModule(*m,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);
}
