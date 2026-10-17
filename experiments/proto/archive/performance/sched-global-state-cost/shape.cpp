// SPDX-License-Identifier: GPL-2.0-only
// Ordinary path reasoning and a divisor-one fast path in selected source bodies.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/MDBuilder.h>
#include <llvm/IR/Dominators.h>
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/Transforms/Utils/BasicBlockUtils.h>
#include <llvm/Transforms/Scalar/CorrelatedValuePropagation.h>
#include <llvm/Transforms/Scalar/JumpThreading.h>
#include <llvm/Transforms/Scalar/GVN.h>
#include <llvm/Transforms/Scalar/ADCE.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <fstream>
using namespace llvm;
static bool repeatedPointerCheck(Function &f){
 SmallPtrSet<Value*,16> seen;
 for(auto &i:instructions(f))if(auto *cmp=dyn_cast<ICmpInst>(&i))if(cmp->isEquality()){
  Value *p=nullptr;if(isa<ConstantPointerNull>(cmp->getOperand(1)))p=cmp->getOperand(0);else if(isa<ConstantPointerNull>(cmp->getOperand(0)))p=cmp->getOperand(1);
  if(p&&!seen.insert(p).second)return true;
 }return false;
}
static unsigned fastDivide(Function &f){
 SmallVector<BinaryOperator*,4> ds;
 for(auto &i:instructions(f))if(auto *b=dyn_cast<BinaryOperator>(&i))if(b->getOpcode()==Instruction::UDiv&&b->getType()->isIntegerTy(32)&&!isa<ConstantInt>(b->getOperand(1)))ds.push_back(b);
 for(auto *d:ds){Value *n=d->getOperand(0),*den=d->getOperand(1);IRBuilder<> b(d);auto *one=b.CreateICmpEQ(den,ConstantInt::get(den->getType(),1));Instruction *yes,*no;SplitBlockAndInsertIfThenElse(one,d,&yes,&no);auto *phi=PHINode::Create(d->getType(),2,"divisor.one.result",d);d->replaceAllUsesWith(phi);phi->addIncoming(n,yes->getParent());phi->addIncoming(d,no->getParent());d->moveBefore(no);cast<BranchInst>(yes->getParent()->getSinglePredecessor()->getTerminator())->setMetadata(LLVMContext::MD_prof,MDBuilder(f.getContext()).createBranchWeights(64,1));}
 return ds.size();
}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;StringRef mode=argv[3];if(mode!="clean"&&mode!="checks"&&mode!="divide")return 4;
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 std::ifstream list(argv[2]);std::string id,name;unsigned selected=0;outs()<<"function,repeated_pointer_check,divisor_one_sites\n";
 while(list>>id>>name){auto *f=m->getFunction(name);if(!f||f->isDeclaration())return 5;DominatorTree dom(*f);LoopInfo loops(dom);if(!loops.empty())return 6;
  bool repeated=repeatedPointerCheck(*f);unsigned ds=0;if(mode=="divide")ds=fastDivide(*f);
  FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());if(mode!="clean"&&repeated){pm.addPass(CorrelatedValuePropagationPass());pm.addPass(JumpThreadingPass());pm.addPass(GVNPass());pm.addPass(ADCEPass());pm.addPass(SimplifyCFGPass());}pm.run(*f,fa);outs()<<name<<','<<repeated<<','<<ds<<'\n';selected++;
 }
 if(selected!=6||verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
