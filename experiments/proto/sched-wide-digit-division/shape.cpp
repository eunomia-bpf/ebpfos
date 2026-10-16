// SPDX-License-Identifier: GPL-2.0-only
#define EBPFOS_DIVIDE_TEST
#include "../sched-cputime-body-cost/shape.cpp"
#include "llvm/Linker/Linker.h"
#include "llvm/Transforms/Utils/Cloning.h"
// Prototype selection names only the measured source function. The imported
// arithmetic helper is pure word IR; the exact old recurrence recognizer
// checks the loop before inserting any new path.
int main(int argc,char **argv) {
 if(argc!=4 && argc!=5)return 2;bool inlining=argc==5 && StringRef(argv[4])=="inline";LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context),helper=parseIRFile(argv[2],error,context);
 if(!module || !helper)return 3;
 auto *source=module->getFunction("cputime_adjust");if(!source)return 4;
 divide_fast(*source,false); // exact recurrence and sole live-out checks
 BasicBlock *fast=nullptr;for(auto &block:*source)if(block.getName()=="divide.high.zero")fast=&block;
 if(!fast)return 5;auto *predecessor=fast->getSinglePredecessor();
 auto *quotient=dyn_cast<BinaryOperator>(&fast->front());
 if(!predecessor || !quotient || quotient->getOpcode()!=Instruction::UDiv)return 6;
 auto *branch=dyn_cast<BranchInst>(predecessor->getTerminator());
 if(!branch || !branch->isConditional() || branch->getSuccessor(0)!=fast)return 7;
 auto *loop=branch->getSuccessor(1);PHINode *remainder=nullptr;
 for(auto &phi:loop->phis())if(phi.getNumIncomingValues()==2) {
  auto *update=dyn_cast<BinaryOperator>(phi.getIncomingValueForBlock(loop));
  if(update && update->getOpcode()==Instruction::Sub)remainder=&phi;
 }
 if(!remainder)return 8;auto *high=remainder->getIncomingValueForBlock(predecessor);
 auto *low=quotient->getOperand(0),*divisor=quotient->getOperand(1);
 if(Linker::linkModules(*module,std::move(helper)))return 9;
 auto *entry=module->getFunction("digit_quotient");if(!entry || entry->isDeclaration())return 10;
 entry->addFnAttr(Attribute::NoInline);entry->setSection(".text");
 IRBuilder<> guard(branch);guard.SetCurrentDebugLocation(branch->getDebugLoc());
 // Repeated arithmetic and guard uses choose one coherent value even for
 // undef; the imported C++ helper receives defined scalar words.
 auto *stableHigh=guard.CreateFreeze(high),*stableLow=guard.CreateFreeze(low),*stableDivisor=guard.CreateFreeze(divisor);
 IRBuilder<> at(quotient);at.SetCurrentDebugLocation(quotient->getDebugLoc());
 auto *replacement=at.CreateCall(entry,{stableHigh,stableLow,stableDivisor});
 quotient->replaceAllUsesWith(replacement);quotient->eraseFromParent();
 branch->setCondition(guard.CreateAnd(guard.CreateICmpNE(stableDivisor,guard.getInt64(0)),guard.CreateICmpULT(stableHigh,stableDivisor)));
 if(inlining){entry->removeFnAttr(Attribute::NoInline);InlineFunctionInfo info;if(!InlineFunction(*replacement,info).isSuccess())return 13;if(!entry->use_empty())return 14;entry->eraseFromParent();}
 // The original loop remains on every invalid/overflow input, preserving
 // the previous compiler's behavior there without inventing an error policy.
 if(verifyModule(*module,&errs()))return 11;
 std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 12;
 WriteBitcodeToFile(*module,output);outs()<<"source,checked_recurrences,helpers,old_fallback_retained\ncputime_adjust,1,"<<(inlining?0:1)<<",1\n";
}
