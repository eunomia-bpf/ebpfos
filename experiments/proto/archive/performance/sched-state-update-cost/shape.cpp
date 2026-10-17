// SPDX-License-Identifier: GPL-2.0-only
// Conditional common-subexpression elimination for a guarded division.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Dominators.h>
#include <llvm/IR/PatternMatch.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/ADCE.h>
using namespace llvm;using namespace llvm::PatternMatch;
static bool same(Value *a,Value *b,unsigned depth=0){
 if(a==b)return true;if(depth>12||a->getType()!=b->getType())return false;
 auto *x=dyn_cast<BinaryOperator>(a),*y=dyn_cast<BinaryOperator>(b);
 if(!x||!y||!x->isIdenticalToWhenDefined(y))return false;
 return same(x->getOperand(0),y->getOperand(0),depth+1)&&same(x->getOperand(1),y->getOperand(1),depth+1);
}
struct Candidate{BinaryOperator *first,*second;PHINode *result;};
static SmallVector<Candidate,2> find(Function &f){
 DominatorTree tree(f);SmallVector<BinaryOperator*,4> divisions;SmallVector<Candidate,2> result;
 for(auto &i:instructions(f))if(i.getOpcode()==Instruction::UDiv&&i.getType()->isIntegerTy(64)&&!cast<BinaryOperator>(i).isExact())divisions.push_back(cast<BinaryOperator>(&i));
 for(auto *first:divisions)for(auto *user:first->users())if(auto *phi=dyn_cast<PHINode>(user)){
  if(phi->getNumIncomingValues()!=2)continue;
  auto *body=first->getParent(),*check=body->getSinglePredecessor();
  auto *go=dyn_cast<BranchInst>(body->getTerminator());if(!check||!go||!go->isUnconditional()||go->getSuccessor(0)!=phi->getParent())continue;
  int actual=phi->getBasicBlockIndex(body),zero=phi->getBasicBlockIndex(check);if(actual<0||zero<0||phi->getIncomingValue(actual)!=first||!match(phi->getIncomingValue(zero),m_Zero()))continue;
  auto *guard=dyn_cast<BranchInst>(check->getTerminator());if(!guard||!guard->isConditional()||guard->getSuccessor(0)!=phi->getParent()||guard->getSuccessor(1)!=body)continue;
  auto *test=dyn_cast<ICmpInst>(guard->getCondition());if(!test||test->getPredicate()!=ICmpInst::ICMP_EQ||test->getOperand(0)!=first->getOperand(1)||!match(test->getOperand(1),m_Zero()))continue;
  for(auto *second:divisions){
   if(second==first||first->getOperand(1)==second->getOperand(1)||!tree.dominates(phi,second)||!same(first->getOperand(0),second->getOperand(0)))continue;
   auto *selected=dyn_cast<SelectInst>(first->getOperand(1));if(!selected||(selected->getTrueValue()!=second->getOperand(1)&&selected->getFalseValue()!=second->getOperand(1)))continue;
   result.push_back({first,second,phi});
  }
 }
 return result;
}
static void share(Candidate c){
 auto *entry=c.second->getParent();auto *slow=entry->splitBasicBlock(c.second,"division.distinct");
 auto *join=slow->splitBasicBlock(c.second->getNextNode(),"division.result");
 auto *phi=PHINode::Create(c.second->getType(),2,"division.cached",&*join->begin());
 SmallVector<Use*,4> uses;for(auto &u:c.second->uses())uses.push_back(&u);for(auto *u:uses)u->set(phi);
 phi->addIncoming(c.second,slow);phi->addIncoming(c.result,entry);
 auto *old=entry->getTerminator();IRBuilder<> b(old);b.SetCurrentDebugLocation(c.second->getDebugLoc());
 b.CreateCondBr(b.CreateICmpEQ(c.first->getOperand(1),c.second->getOperand(1)),join,slow);old->eraseFromParent();
}
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext context;SMDiagnostic error;auto m=parseIRFile(argv[1],error,context);if(!m)return 3;
 StringRef mode=argv[2];SmallVector<std::pair<Function*,Candidate>,4> candidates;
 for(auto &f:*m)if(!f.isDeclaration())for(auto c:find(f)){outs()<<f.getName()<<",conditional_quotient_reuse\n";candidates.push_back({&f,c});}
 if(candidates.size()!=1)return 4;if(mode!="base"&&mode!="clean"&&mode!="share")return 5;
 if(mode=="share")for(auto c:candidates)share(c.second);
 if(mode!="base"){
  PassBuilder passes;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;passes.registerLoopAnalyses(la);passes.registerFunctionAnalyses(fa);passes.registerCGSCCAnalyses(ca);passes.registerModuleAnalyses(ma);passes.crossRegisterProxies(la,fa,ca,ma);
  for(auto c:candidates){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(ADCEPass());pm.run(*c.first,fa);}
 }
 if(verifyModule(*m,&errs()))return 6;std::error_code e;raw_fd_ostream out(argv[3],e);if(e)return 7;WriteBitcodeToFile(*m,out);return 0;
}
