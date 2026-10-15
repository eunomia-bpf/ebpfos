// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==4);LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);assert(m);
 StringRef mode=argv[2];auto *f=m->getFunction("lock_control");assert(f);
 if(mode=="map") {
  auto *g=m->getNamedGlobal("log_wait");assert(g && g->isDeclaration());
  g->setInitializer(ConstantAggregateZero::get(g->getValueType()));g->setSection(".bss.bad_head");
 } else {
  assert(mode=="null" || mode=="scalar");unsigned count=0;
  for(User *u:f->users())if(auto *call=dyn_cast<CallInst>(u)) {
   auto *pointer=cast<PointerType>(f->getArg(0)->getType());
   Constant *value=mode=="null" ? cast<Constant>(ConstantPointerNull::get(pointer)) :
       ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),1),pointer);
   call->setArgOperand(0,value);++count;
  }
  assert(count==1);
 }
 assert(!verifyModule(*m,&errs()));std::error_code ec;raw_fd_ostream out(argv[3],ec);assert(!ec);WriteBitcodeToFile(*m,out);
}
