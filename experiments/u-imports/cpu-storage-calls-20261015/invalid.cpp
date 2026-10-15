// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 1;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 2;
 Function *forward=nullptr;
 for(Function &f:*m)if(!f.isDeclaration() && f.size()==1 && f.getEntryBlock().size()==2)
  if(auto *native=dyn_cast<CallInst>(&f.getEntryBlock().front()))
   if(native->getCalledFunction() && native->getCalledFunction()->getName()=="mlock_folio_batch")forward=&f;
 if(!forward)return 6;
 unsigned changed=0;StringRef mode=argv[2];
 for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
  if(call->getCalledFunction()==forward) {
   IRBuilder<> b(call);auto *p=call->getArgOperand(0);Value *replacement=nullptr;
   if(mode=="null")replacement=ConstantPointerNull::get(b.getPtrTy());
   if(mode=="scalar")replacement=ConstantExpr::getIntToPtr(b.getInt64(19),b.getPtrTy());
   if(mode=="map")replacement=new GlobalVariable(*m,ArrayType::get(b.getInt8Ty(),256),false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(ArrayType::get(b.getInt8Ty(),256)),"invalid_map");
   if(mode=="interior")replacement=b.CreateGEP(b.getInt8Ty(),p,b.getInt64(1));
   if(mode=="wrong-record") {replacement=p;while(auto *g=dyn_cast<GEPOperator>(replacement))replacement=g->getPointerOperand();}
   if(!replacement)return 3;call->setArgOperand(0,replacement);++changed;
  }
 if(changed!=1 || verifyModule(*m,&errs()))return 4;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 5;WriteBitcodeToFile(*m,out);
}
