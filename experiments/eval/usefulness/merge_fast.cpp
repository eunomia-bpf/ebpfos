// SPDX-License-Identifier: GPL-2.0-only
// Evaluation-only source revision: compare the two anon_vma values first.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Dominators.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4&&argc!=5)return 2;LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 auto *function=module->getFunction(argv[2]);if(!function)return 4;
 bool defer=argc==5&&StringRef(argv[4])=="defer";
 if(argc==5&&StringRef(argv[4])=="invalid") {
  IRBuilder<> builder(&*function->getEntryBlock().getFirstInsertionPt());
  auto *address=ConstantExpr::getIntToPtr(builder.getInt64(0x12345678),builder.getPtrTy());
  builder.CreateLoad(builder.getInt32Ty(),address)->setVolatile(true);
 }else {
 if(argc==5&&!defer)return 11;
 SmallVector<ICmpInst*,4> matches;
 for(auto &block:*function)for(auto &instruction:block)
  if(auto *cmp=dyn_cast<ICmpInst>(&instruction))
   if(cmp->getPredicate()==CmpInst::ICMP_EQ&&isa<IntToPtrInst>(cmp->getOperand(0))&&isa<IntToPtrInst>(cmp->getOperand(1))&&
      cast<Instruction>(cmp->getOperand(0))->getParent()==cast<Instruction>(cmp->getOperand(1))->getParent())
    matches.push_back(cmp);
 if(matches.size()!=1){errs()<<"expected one final anon_vma comparison; found "<<matches.size()<<'\n';return 5;}
 auto *comparison=matches.front();auto *left=cast<Instruction>(comparison->getOperand(0));
 auto *right=cast<Instruction>(comparison->getOperand(1));
 if(left->getParent()!=right->getParent())return 6;
 auto *block=left->getParent();auto *terminator=block->getTerminator();
 if(!isa<BranchInst>(terminator)||!cast<BranchInst>(terminator)->isConditional())return 7;
 DominatorTree tree(*function);if(!tree.dominates(block,comparison->getParent()))return 8;
 auto *original=block->splitBasicBlock(terminator,"merge.original");
 block->getTerminator()->eraseFromParent();
 auto *fast=BasicBlock::Create(context,"merge.shared",function,original);
 IRBuilder<> success(fast);success.CreateRet(success.getInt1(!defer));
 IRBuilder<> builder(block);builder.SetCurrentDebugLocation(comparison->getDebugLoc());
 Value *condition=builder.CreateICmpEQ(left,right,"merge.already.shared");
 if(defer)condition=builder.CreateAnd(condition,builder.CreateIsNotNull(left),"merge.populated.shared");
 builder.CreateCondBr(condition,fast,original);
 // All original reads, fork-child tests, volatile list accesses, and false
 // paths remain. No authority, argument contract, or type layout changes.
 }
 if(verifyModule(*module,&errs()))return 9;
 std::error_code error;raw_fd_ostream output(argv[3],error,sys::fs::OF_None);
 if(error)return 10;WriteBitcodeToFile(*module,output);return 0;
}
