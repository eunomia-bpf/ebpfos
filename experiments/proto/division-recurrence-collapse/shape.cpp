// SPDX-License-Identifier: GPL-2.0-only
// One selected recurrence: replace its positive-divisor path with exact
// quotient/remainder arithmetic; retain the original zero-divisor path.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
static void collapse(Function &f,bool bad) {
 DominatorTree dt(f);LoopInfo li(dt);
 if(std::distance(li.begin(),li.end())!=1)report_fatal_error("Expected one loop");
 auto *loop=*li.begin();if(loop->getNumBlocks()!=1)report_fatal_error("Expected single-block loop");
 auto *bb=loop->getHeader();auto *outside=loop->getLoopPredecessor();auto *exit=loop->getExitBlock();
 if(!outside || outside!=&f.getEntryBlock() || !exit)report_fatal_error("Unexpected exits");
 auto *n=f.getArg(0),*d=f.getArg(1);Value *wide=nullptr;PHINode *q=nullptr,*r=nullptr;BinaryOperator *sub=nullptr,*add=nullptr;
 unsigned real=0;
 for(auto &i:*bb) {
  if(isa<DbgInfoIntrinsic>(i))continue;++real;
  if(auto *p=dyn_cast<PHINode>(&i)){if(p->getType()->isIntegerTy(64))r=p;else if(p->getType()->isIntegerTy(32))q=p;}
  if(i.getOpcode()==Instruction::Sub)sub=cast<BinaryOperator>(&i);
  if(i.getOpcode()==Instruction::Add)add=cast<BinaryOperator>(&i);
 }
 if(real!=6 || !q || !r || !sub || !add)report_fatal_error("Unexpected recurrence operations");
 wide=sub->getOperand(1);auto *z=dyn_cast<ZExtInst>(wide);auto *one=dyn_cast<ConstantInt>(add->getOperand(1));
 auto *zero=dyn_cast<ConstantInt>(q->getIncomingValueForBlock(outside));
 auto *guard=cast<BranchInst>(bb->getTerminator());auto *cmp=dyn_cast<ICmpInst>(guard->getCondition());
 auto *pre=cast<BranchInst>(outside->getTerminator());auto *pcmp=dyn_cast<ICmpInst>(pre->getCondition());
 if(!z || z->getOperand(0)!=d || sub->getOperand(0)!=r || add->getOperand(0)!=q || !one || !one->isOne() || !zero || !zero->isZero() ||
    r->getIncomingValueForBlock(outside)!=n || r->getIncomingValueForBlock(bb)!=sub || q->getIncomingValueForBlock(bb)!=add ||
    !cmp || cmp->getPredicate()!=ICmpInst::ICMP_ULT || cmp->getOperand(0)!=sub || cmp->getOperand(1)!=wide ||
    guard->getSuccessor(0)!=exit || guard->getSuccessor(1)!=bb || !pcmp || pcmp->getPredicate()!=ICmpInst::ICMP_UGT ||
    pcmp->getOperand(0)!=wide || pcmp->getOperand(1)!=n || pre->getSuccessor(0)!=exit || pre->getSuccessor(1)!=bb)
  report_fatal_error("Recurrence does not match unsigned repeated subtraction");
 PHINode *outq=nullptr,*outr=nullptr;unsigned stores=0;
 for(auto &i:*exit) {
  if(auto *p=dyn_cast<PHINode>(&i)){if(p->getIncomingValueForBlock(bb)==add)outq=p;if(p->getIncomingValueForBlock(bb)==sub)outr=p;}
  if(auto *s=dyn_cast<StoreInst>(&i)){++stores;if(s->getPointerOperand()!=f.getArg(2)||s->isVolatile()||s->isAtomic())report_fatal_error("Unexpected store");}
 }
 if(!outq||!outr||stores!=1)report_fatal_error("Unexpected result effects");
 auto &c=f.getContext();auto *entry=BasicBlock::Create(c,"divisor.domain",&f,outside);auto *fast=BasicBlock::Create(c,"arithmetic",&f,exit);
 IRBuilder<> b(entry);b.SetCurrentDebugLocation(pre->getDebugLoc());b.CreateCondBr(b.CreateICmpNE(d,b.getInt32(0)),fast,outside);
 b.SetInsertPoint(fast);auto *divisor=b.CreateZExt(d,b.getInt64Ty());auto *quotient=b.CreateUDiv(n,divisor,"quotient.full");auto *narrow=b.CreateTrunc(quotient,b.getInt32Ty(),"quotient.u32");
 // bad is a native-only negative control: truncate before deriving remainder.
 Value *remainder=bad?b.CreateSub(n,b.CreateMul(b.CreateZExt(narrow,b.getInt64Ty()),divisor)):b.CreateURem(n,divisor,"remainder.full");
 b.CreateBr(exit);outq->addIncoming(narrow,fast);outr->addIncoming(remainder,fast);
}
static void makeStatic(Function &f,Module &m) {
 f.setLinkage(GlobalValue::InternalLinkage);auto *sp=f.getSubprogram();if(!sp)report_fatal_error("Missing source scope");auto &c=m.getContext();
 auto *local=DISubprogram::getDistinct(c,sp->getScope(),sp->getName(),sp->getLinkageName(),sp->getFile(),sp->getLine(),sp->getType(),sp->getScopeLine(),sp->getContainingType(),sp->getVirtualIndex(),sp->getThisAdjustment(),sp->getFlags(),sp->getSPFlags()|DISubprogram::SPFlagLocalToUnit,sp->getUnit(),sp->getTemplateParams(),sp->getDeclaration(),nullptr,sp->getThrownTypes(),sp->getAnnotations(),sp->getTargetFuncName());
 ValueToValueMapTy map;map.MD()[sp].reset(local);for(auto *unit:m.getNamedMetadata("llvm.dbg.cu")->operands())map.MD()[unit].reset(unit);
 local->replaceRetainedNodes(cast<MDTuple>(MapMetadata(sp->getRetainedNodes().get(),map,RF_IgnoreMissingLocals)));RemapFunction(f,map,RF_IgnoreMissingLocals);f.setSubprogram(local);
}
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 auto *f=m->getFunction("iter_div_u64_rem");if(!f)return 4;StringRef shape(argv[2]),mode(argv[3]),bound(argv[4]);
 if(shape!="original"&&shape!="collapse"&&shape!="bad")return 5;if(shape!="original")collapse(*f,shape=="bad");
 if(mode=="native")f->setName("saved_div_"+shape);
 else {
  if(shape=="bad" || (mode!="global"&&mode!="static"))return 6;if(mode=="static")makeStatic(*f,*m);
  auto *entry=m->getFunction("__wk_load_test");if(!entry)return 7;SmallVector<CallInst*,2> calls;
  for(auto &bb:*entry)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call&&call->getCalledFunction()==f)calls.push_back(call);
  if(calls.size()!=1)return 8;auto *call=calls[0];IRBuilder<> b(call);b.SetCurrentDebugLocation(call->getDebugLoc());
  if(bound!="unrestricted") {
   auto *before=call->getParent();auto *after=before->splitBasicBlock(call,"positive.call");before->getTerminator()->eraseFromParent();
   auto *skip=BasicBlock::Create(c,"zero.skip",entry);IRBuilder<> stop(skip);stop.SetCurrentDebugLocation(call->getDebugLoc());stop.CreateRet(ConstantInt::get(entry->getReturnType(),0));
   b.SetInsertPoint(before);b.CreateCondBr(b.CreateICmpNE(call->getArgOperand(1),b.getInt32(0)),after,skip);b.SetInsertPoint(call);
   if(bound!="positive") {
    uint64_t limit=0;if(bound.getAsInteger(10,limit)||!limit)return 9;
    // Diagnostic caller only: quotient 0..limit and remainder < divisor.
    auto *d=b.CreateZExt(call->getArgOperand(1),b.getInt64Ty());auto *raw=call->getArgOperand(0);
    auto *q=b.CreateURem(raw,b.getInt64(limit+1));auto *r=b.CreateURem(raw,d);call->setArgOperand(0,b.CreateAdd(b.CreateMul(q,d),r));
   }
  }
 }
 DominatorTree dt(*f);LoopInfo li(dt);unsigned inst=0;for(auto &bb:*f)inst+=bb.size();
 outs()<<"shape,linkage,caller,blocks,loops,ir_instructions\n"<<shape<<','<<mode<<','<<bound<<','<<f->size()<<','<<li.getLoopsInPreorder().size()<<','<<inst<<'\n';
 if(verifyModule(*m,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 11;WriteBitcodeToFile(*m,out);
}
