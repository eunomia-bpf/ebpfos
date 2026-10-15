// SPDX-License-Identifier: GPL-2.0-only
// Delay iterator construction until a source loop actually takes its back edge.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Dominators.h>
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/Transforms/Utils/ValueMapper.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/Scalar/InstSimplifyPass.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
struct Plan{BasicBlock *init,*header,*body,*advance,*cleanup,*exit;PHINode *state;Value *initial,*next;BranchInst *decision;};
static bool callName(Instruction &i,StringRef name){auto *c=dyn_cast<CallBase>(&i);return c&&c->getCalledFunction()&&c->getCalledFunction()->getName()==name;}
static SmallVector<Plan,2> find(Function &f){
 DominatorTree dt(f);LoopInfo loops(dt);SmallVector<Plan,2> out;
 for(auto *loop:loops.getLoopsInPreorder()){
  auto *h=loop->getHeader(),*init=loop->getLoopPreheader();if(!init||!init->getSinglePredecessor())continue;
  unsigned news=0;bool pure=true;for(auto &i:*init){if(callName(i,"bpf_iter_num_new")){news++;if(!i.use_empty())pure=false;}else if(i.mayHaveSideEffects()&&!isa<DbgInfoIntrinsic>(i))pure=false;}if(news!=3||!pure)continue;
  PHINode *state=nullptr;for(auto &p:h->phis()){if(state||!p.getType()->isPointerTy()){state=nullptr;break;}state=&p;}if(!state||state->getNumIncomingValues()!=2)continue;
  auto *hb=dyn_cast<BranchInst>(h->getTerminator());if(!hb||!hb->isConditional())continue;BasicBlock *body=nullptr;for(auto *s:successors(h))if(loop->contains(s)){if(body){body=nullptr;break;}body=s;}if(!body)continue;
  auto *branch=dyn_cast<BranchInst>(body->getTerminator());if(!branch||!branch->isConditional())continue;auto *cleanup=branch->getSuccessor(0),*advance=branch->getSuccessor(1);if(loop->contains(cleanup)||!loop->contains(advance)||advance->getSinglePredecessor()!=body)continue;
  auto *cleanupBranch=dyn_cast<BranchInst>(cleanup->getTerminator());if(!cleanupBranch||!cleanupBranch->isUnconditional())continue;auto *exit=cleanupBranch->getSuccessor(0);
  unsigned destroys=0;for(auto &i:*cleanup)if(callName(i,"bpf_iter_num_destroy"))destroys++;if(destroys!=news)continue;
  int entry=state->getBasicBlockIndex(init);if(entry<0)continue;Value *initial=state->getIncomingValue(entry),*next=state->getIncomingValue(1-entry);auto *nextI=dyn_cast<Instruction>(next);if(!nextI||nextI->getParent()!=body)continue;
  auto *cmp=dyn_cast<ICmpInst>(branch->getCondition());if(!cmp||cmp->getPredicate()!=ICmpInst::ICMP_EQ||cmp->getOperand(0)!=next||!isa<ConstantPointerNull>(cmp->getOperand(1)))continue;
  bool allowed=true;for(auto &i:*body)if(i.mayHaveSideEffects()&&!isa<DbgInfoIntrinsic>(i)){
   auto *c=dyn_cast<CallBase>(&i);if(!c||!c->getCalledFunction()||!c->getCalledFunction()->hasFnAttribute("ebpfos.checked.read"))allowed=false;
  }if(!allowed)continue;
  for(auto &phi:exit->phis())for(unsigned j=0;j<phi.getNumIncomingValues();j++)if(phi.getIncomingValue(j)==state&&phi.getIncomingBlock(j)!=cleanup&&!dt.dominates(advance,phi.getIncomingBlock(j)))allowed=false;
  if(allowed)out.push_back({init,h,body,advance,cleanup,exit,state,initial,next,branch});
 }
 return out;
}
static void peel(Plan p){
 Function *f=p.init->getParent();auto *pred=p.init->getSinglePredecessor();ValueToValueMapTy map;map[p.state]=p.initial;
 auto *first=BasicBlock::Create(f->getContext(),"source.first",f,p.init),*body=BasicBlock::Create(f->getContext(),"source.first.read",f,p.init),*done=BasicBlock::Create(f->getContext(),"source.first.done",f,p.init);
 map[p.header]=first;map[p.body]=body;map[p.advance]=p.init;map[p.cleanup]=done;
 for(auto &i:*p.header)if(!isa<PHINode>(i)){auto *n=i.clone();n->insertInto(first,first->end());map[&i]=n;}
 for(auto &i:*p.body){auto *n=i.clone();n->insertInto(body,body->end());map[&i]=n;}
 for(auto *block:{first,body})for(auto &i:*block)RemapInstruction(&i,map,RF_IgnoreMissingLocals|RF_NoModuleLevelChanges);
 BranchInst::Create(p.exit,done);
 for(auto &phi:p.exit->phis()){int n=phi.getBasicBlockIndex(p.cleanup);if(n<0)report_fatal_error("missing original cleanup value");Value *v=MapValue(phi.getIncomingValue(n),map,RF_IgnoreMissingLocals|RF_NoModuleLevelChanges);phi.addIncoming(v,done);}
 auto *edge=pred->getTerminator();for(unsigned i=0;i<edge->getNumSuccessors();i++)if(edge->getSuccessor(i)==p.init)edge->setSuccessor(i,first);
 auto *current=PHINode::Create(p.state->getType(),2,"source.previous",&*p.advance->begin());current->addIncoming(p.state,p.body);current->addIncoming(p.initial,p.init);
 auto *next=PHINode::Create(p.next->getType(),2,"source.next",&*p.advance->begin());next->addIncoming(p.next,p.body);next->addIncoming(map[p.next],p.init);
 p.state->removeIncomingValue(p.init);p.state->setIncomingValue(0,next);
 for(auto &phi:p.exit->phis())for(unsigned j=0;j<phi.getNumIncomingValues();j++)if(phi.getIncomingValue(j)==p.state&&phi.getIncomingBlock(j)!=p.cleanup)phi.setIncomingValue(j,current);
 cast<BranchInst>(p.init->getTerminator())->setSuccessor(0,p.advance);
}
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="base"&&mode!="clean"&&mode!="peel")return 4;SmallVector<std::pair<Function*,Plan>,2> plans;
 for(auto &f:*m)if(!f.isDeclaration())for(auto p:find(f)){outs()<<f.getName()<<",delay_iterator_creation\n";plans.push_back({&f,p});}if(plans.size()!=1)return 5;
 if(mode=="peel")for(auto p:plans)peel(p.second);
 if(mode!="base"){
  PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
  for(auto p:plans){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*p.first,fa);}
 }
 if(verifyModule(*m,&errs()))return 6;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);return 0;
}
