// SPDX-License-Identifier: GPL-2.0-only
// Selected source-CAS diagnostic. No name-based rewrite or budget change.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
static bool success(Value *v, AtomicCmpXchgInst *cx) {
 auto *e=dyn_cast<ExtractValueInst>(v);
 return e && e->getAggregateOperand()==cx && e->getIndices()==ArrayRef<unsigned>{1};
}
static bool collapse(Function &f) {
 if(f.size()!=3) return false;
 auto *entry=&f.getEntryBlock(); auto *branch=dyn_cast<BranchInst>(entry->getTerminator());
 if(!branch || !branch->isConditional())return false;
 auto *exit=branch->getSuccessor(0), *loop=branch->getSuccessor(1);
 auto *latch=dyn_cast<BranchInst>(loop->getTerminator());
 if(!latch || !latch->isConditional() || latch->getSuccessor(0)!=exit || latch->getSuccessor(1)!=loop)return false;
 AtomicCmpXchgInst *first=nullptr,*repeat=nullptr; LoadInst *load=nullptr;
 for(auto &i:*entry) {
  if(auto *cx=dyn_cast<AtomicCmpXchgInst>(&i)){if(first)return false;first=cx;}
  if(auto *l=dyn_cast<LoadInst>(&i)){if(load)return false;load=l;}
 }
 for(auto &i:*loop) if(auto *cx=dyn_cast<AtomicCmpXchgInst>(&i)){if(repeat)return false;repeat=cx;}
 if(!first || !repeat || !load || !success(branch->getCondition(),first) || !success(latch->getCondition(),repeat))return false;
 if(first->isWeak() || repeat->isWeak() || !first->isVolatile() || !repeat->isVolatile() || !load->isVolatile())return false;
 if(first->getSuccessOrdering()!=AtomicOrdering::SequentiallyConsistent || first->getFailureOrdering()!=AtomicOrdering::SequentiallyConsistent ||
    repeat->getSuccessOrdering()!=first->getSuccessOrdering() || repeat->getFailureOrdering()!=first->getFailureOrdering() ||
    first->getSyncScopeID()!=SyncScope::System || repeat->getSyncScopeID()!=SyncScope::System)return false;
 if(first->getPointerOperand()!=repeat->getPointerOperand() || load->getPointerOperand()!=first->getPointerOperand() || first->getCompareOperand()!=load)return false;
 auto *o1=dyn_cast<BinaryOperator>(first->getNewValOperand()), *o2=dyn_cast<BinaryOperator>(repeat->getNewValOperand());
 if(!o1 || !o2 || o1->getOpcode()!=Instruction::Or || o2->getOpcode()!=Instruction::Or ||
    o1->getOperand(0)!=load || o2->getOperand(0)!=repeat->getCompareOperand())return false;
 auto *mask=dyn_cast<ConstantInt>(o1->getOperand(1));
 if(!mask || o2->getOperand(1)!=mask || !load->getType()->isIntegerTy(32) || first->getAlign()!=Align(4) || repeat->getAlign()!=Align(4))return false;
 auto *old=dyn_cast<ExtractValueInst>(repeat->getCompareOperand());
 auto *phi=old?dyn_cast<PHINode>(old->getAggregateOperand()):nullptr;
 if(!old || old->getIndices()!=ArrayRef<unsigned>{0} || !phi || phi->getNumIncomingValues()!=2 ||
    phi->getIncomingValueForBlock(entry)!=first || phi->getIncomingValueForBlock(loop)!=repeat)return false;
 // Reject calls/effects beyond debug records and empty compiler barriers.
 auto permitted=[](Instruction &i){
  if(isa<DbgInfoIntrinsic>(i))return true;
  if(auto *call=dyn_cast<CallInst>(&i)) {
   auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
   return assembly && assembly->getAsmString().empty() && assembly->getConstraintString()=="~{memory}" && call->arg_empty();
  }
  return isa<PHINode>(i)||isa<GetElementPtrInst>(i)||isa<LoadInst>(i)||isa<BinaryOperator>(i)||
         isa<AtomicCmpXchgInst>(i)||isa<ExtractValueInst>(i)||isa<BranchInst>(i);
 };
 for(auto *b:{entry,loop})for(auto &i:*b)if(!permitted(i))return false;
 for(auto &i:*exit) {
  if(auto *p=dyn_cast<PHINode>(&i)) {
   if(p->getNumIncomingValues()!=2 || p->getIncomingValueForBlock(entry)!=load || p->getIncomingValueForBlock(loop)!=old)return false;
  } else if(i.mayHaveSideEffects() && !isa<ReturnInst>(i) && !isa<DbgInfoIntrinsic>(i))return false;
 }
 IRBuilder<> b(first); b.SetCurrentDebugLocation(first->getDebugLoc());
 auto *rmw=b.CreateAtomicRMW(AtomicRMWInst::Or,first->getPointerOperand(),mask,Align(4),AtomicOrdering::SequentiallyConsistent);
 rmw->setVolatile(true); rmw->setName("source.atomic.or.old");
 // Retain the initial READ_ONCE and compiler barriers. Only retries vanish.
 for(auto i=exit->begin();i!=exit->end();) {
  auto *p=dyn_cast<PHINode>(&*i++);if(!p)continue;p->replaceAllUsesWith(rmw);p->eraseFromParent();
 }
 branch->eraseFromParent();b.SetInsertPoint(entry);b.CreateBr(exit);
 loop->dropAllReferences();loop->eraseFromParent();
 first->replaceAllUsesWith(PoisonValue::get(first->getType()));first->eraseFromParent();
 // DCE pure unused calculations/debug operands, but keep volatile load/barriers.
 bool changed;
 do {
  changed=false;
  for(auto i=entry->begin();i!=entry->end();) {
   auto *inst=&*i++;
   if(!inst->isTerminator() && !inst->mayHaveSideEffects() && inst->use_empty()){inst->eraseFromParent();changed=true;}
  }
 }while(changed);
 return true;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);
 if(!m){err.print(argv[0],errs());return 3;}
 auto *f=m->getFunction(argv[2]);if(!f || f->isDeclaration())return 4;
 bool requested=StringRef(argv[3])=="collapse";
 if(requested && !collapse(*f)){errs()<<"Selected shape refused\n";return 5;}
 unsigned cx=0,rmw=0,loads=0;
 for(auto &bb:*f)for(auto &i:bb){cx+=isa<AtomicCmpXchgInst>(i);rmw+=isa<AtomicRMWInst>(i);loads+=isa<LoadInst>(i);}
 outs()<<"function,change,blocks,cmpxchg,atomicrmw,loads\n"<<f->getName()<<','<<(requested?"atomic_or":"original")<<','<<f->size()<<','<<cx<<','<<rmw<<','<<loads<<'\n';
 if(verifyModule(*m,&errs()))return 6;
 std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);
}
