// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 auto *source=module->getFunction("cputime_adjust");if(!source)return 4;
 DominatorTree dt(*source);LoopInfo loops(dt);if(std::distance(loops.begin(),loops.end())!=1)return 5;
 auto *loop=*loops.begin();auto *head=loop->getHeader(),*before=loop->getLoopPredecessor();StringRef mode(argv[2]);unsigned changed=0;
 for(auto &instruction:make_early_inc_range(*head)) {
  if(auto *cmp=dyn_cast<ICmpInst>(&instruction)) {
   auto *right=dyn_cast<ConstantInt>(cmp->getOperand(1));
   if(mode=="trip-count" && cmp->getPredicate()==ICmpInst::ICMP_ULT && right && right->equalsInt(63)){cmp->setOperand(1,ConstantInt::get(right->getType(),62));++changed;}
   if(mode=="subtraction" && cmp->getPredicate()==ICmpInst::ICMP_UGE){cmp->setPredicate(ICmpInst::ICMP_UGT);++changed;}
   if(mode=="carry" && cmp->getPredicate()==ICmpInst::ICMP_SLT && right && right->isZero()){cmp->setPredicate(ICmpInst::ICMP_SLE);++changed;}
  }
  if(auto *phi=dyn_cast<PHINode>(&instruction)) {
   auto *initial=dyn_cast<ConstantInt>(phi->getIncomingValueForBlock(before));
   if(mode=="bit-initial" && initial && initial->equalsInt(63)){phi->setIncomingValue(phi->getBasicBlockIndex(before),ConstantInt::get(initial->getType(),62));++changed;}
  }
  if(auto *operation=dyn_cast<BinaryOperator>(&instruction))
   if(mode=="bit-order" && operation->getOpcode()==Instruction::LShr && isa<PHINode>(operation->getOperand(1))){
    auto *wrong=BinaryOperator::CreateShl(operation->getOperand(0),operation->getOperand(1),"wrong.bit.order",operation);operation->replaceAllUsesWith(wrong);operation->eraseFromParent();++changed;
   }
 }
 if(mode=="effect"){IRBuilder<> builder(head->getTerminator());auto *load=builder.CreateLoad(builder.getInt64Ty(),source->getArg(0));load->setVolatile(true);++changed;}
 if(mode=="live-out"){IRBuilder<> builder(&*loop->getExitBlock()->getFirstInsertionPt());PHINode *remainder=nullptr;for(auto &phi:head->phis())if(auto *update=dyn_cast<BinaryOperator>(phi.getIncomingValueForBlock(head)))if(update->getOpcode()==Instruction::Sub)remainder=&phi;if(!remainder)return 6;builder.CreateStore(remainder,source->getArg(2));++changed;}
 if(changed!=1 || verifyModule(*module,&errs()))return 7;
 std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 8;WriteBitcodeToFile(*module,output);return 0;
}
