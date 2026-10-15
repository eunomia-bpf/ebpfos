// SPDX-License-Identifier: GPL-2.0-only
// Direct, finite prefix of a private saved-state loop; exact original remainder.
#pragma push_macro("main")
#undef main
#define main earlier_group_main
#include "../sched-priority-callback-groups/shape.cpp"
#undef main
#pragma pop_macro("main")
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/Dominators.h>
#include <llvm/Transforms/Scalar/SROA.h>
#include <llvm/Transforms/Utils/PromoteMemToReg.h>
using namespace llvm;
static bool stateUses(Value *value,Value *base,const DataLayout &dl,uint64_t &bytes,bool driver,SmallPtrSetImpl<Value*> &seen,const SmallPtrSetImpl<CallInst*> *drivers=nullptr){
 if(!seen.insert(value).second)return true;
 for(auto *u:value->users()){
  if(auto *gep=dyn_cast<GetElementPtrInst>(u)){int64_t offset=0;if(GetPointerBaseWithConstantOffset(gep,offset,dl)!=base||offset<0||!stateUses(gep,base,dl,bytes,driver,seen,drivers))return false;continue;}
  if(auto *load=dyn_cast<LoadInst>(u)){int64_t offset=0;auto size=dl.getTypeStoreSize(load->getType());if(load->getPointerOperand()!=value||load->isVolatile()||load->isAtomic()||GetPointerBaseWithConstantOffset(value,offset,dl)!=base||offset<0||size.isScalable()||size.getFixedValue()>8||!isPowerOf2_64(size.getFixedValue())||uint64_t(offset)%size.getFixedValue())return false;bytes=std::max(bytes,uint64_t(offset)+size.getFixedValue());continue;}
  if(auto *store=dyn_cast<StoreInst>(u)){int64_t offset=0;auto size=dl.getTypeStoreSize(store->getValueOperand()->getType());if(store->getPointerOperand()!=value||store->isVolatile()||store->isAtomic()||GetPointerBaseWithConstantOffset(value,offset,dl)!=base||offset<0||size.isScalable()||size.getFixedValue()>8||!isPowerOf2_64(size.getFixedValue())||uint64_t(offset)%size.getFixedValue())return false;if(store->getValueOperand()->getType()->isPointerTy()&&getUnderlyingObject(store->getValueOperand())==base)return false;bytes=std::max(bytes,uint64_t(offset)+size.getFixedValue());continue;}
  if(auto *cmp=dyn_cast<ICmpInst>(u)){if(!cmp->isEquality()||(!isa<ConstantPointerNull>(cmp->getOperand(0))&&!isa<ConstantPointerNull>(cmp->getOperand(1))))return false;continue;}
  if(isa<DbgInfoIntrinsic>(u))continue;
  if(auto *call=dyn_cast<CallInst>(u)){
   if(auto *intr=dyn_cast<IntrinsicInst>(call))if(intr->getIntrinsicID()==Intrinsic::lifetime_start||intr->getIntrinsicID()==Intrinsic::lifetime_end)continue;
   if(driver&&helper(call)&&call->arg_size()==4&&call->getArgOperand(2)==value&&drivers&&drivers->contains(call))continue;
  }
  errs()<<"unsupported state use: "<<*u<<'\n';return false;
 }return true;
}
static AllocaInst *origin(CallInst *call,uint64_t bytes){
 SmallPtrSet<Function*,4> seen;SmallPtrSet<CallInst*,4> drivers;
 for(;;){
  drivers.insert(call);
  auto *ctx=call->getArgOperand(2);int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(ctx,offset,call->getModule()->getDataLayout());if(offset)return nullptr;
  if(auto *slot=dyn_cast<AllocaInst>(base)){
   auto &dl=call->getModule()->getDataLayout();auto size=slot->getAllocationSize(dl);if(!size||size->isScalable()||size->getFixedValue()!=bytes)return nullptr;
   uint64_t actual=0;SmallPtrSet<Value*,32> uses;if(!stateUses(slot,slot,dl,actual,true,uses,&drivers)||actual!=bytes)return nullptr;
   // A newly created private object cannot be observed outside these drivers.
   // Require initialization before the outer helper, including unused words.
   SmallVector<bool,16> initialized(bytes/8,false);DominatorTree dt(*call->getFunction());
   for(auto &i:instructions(call->getFunction()))if(auto *store=dyn_cast<StoreInst>(&i)){int64_t off=0;if(GetPointerBaseWithConstantOffset(store->getPointerOperand(),off,dl)==slot&&off>=0&&uint64_t(off)<bytes&&dl.getTypeStoreSize(store->getValueOperand()->getType())==8&&dt.dominates(store,call))initialized[off/8]=true;}
   if(llvm::is_contained(initialized,false))return nullptr;return slot;
  }
  auto *arg=dyn_cast<Argument>(base);if(!arg||arg->getArgNo()!=1){errs()<<"state origin is neither local allocation nor callback context\n";return nullptr;}auto *owner=arg->getParent();if(owner!=call->getFunction()||!owner->hasOneUse()||!seen.insert(owner).second){errs()<<"shared or cyclic state owner "<<owner->getName()<<'\n';return nullptr;}
  uint64_t extent=0;SmallPtrSet<Value*,32> uses;if(!stateUses(arg,arg,call->getModule()->getDataLayout(),extent,true,uses,&drivers)||extent>bytes)return nullptr;
  auto *parent=dyn_cast<CallInst>(*owner->user_begin());if(!parent||!helper(parent)||parent->arg_size()!=4||parent->getArgOperand(1)!=owner)return nullptr;call=parent;
 }
}
static Function *candidate(CallInst *call,unsigned prefix,uint64_t &bytes){
 auto *cb=leaf(call,1);if(!cb||cast<ConstantInt>(call->getArgOperand(0))->getZExtValue()<=prefix)return nullptr;
 SmallPtrSet<Value*,32> seen;bytes=0;if(!stateUses(cb->getArg(1),cb->getArg(1),call->getModule()->getDataLayout(),bytes,false,seen)||!bytes||bytes%8||bytes>256){errs()<<"unsupported callback state in "<<cb->getName()<<", bytes="<<bytes<<'\n';return nullptr;}if(!origin(call,bytes)){errs()<<"missing private initialized origin, bytes="<<bytes<<'\n';return nullptr;}return cb;
}
int main(int argc,char **argv){
 if(argc!=5)return 2;unsigned prefix=0;if(StringRef(argv[2]).getAsInteger(10,prefix)||prefix<2||prefix>128)return 3;StringRef mode=argv[3];if(mode!="memory"&&mode!="ssa")return 4;
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 5;
 SmallVector<CallInst*,4> calls;for(auto &f:*m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)){uint64_t bytes=0;if(candidate(call,prefix,bytes))calls.push_back(call);}if(calls.empty())return 6;
 SmallPtrSet<Function*,4> changed;
 for(auto *call:calls){uint64_t bytes=0;auto *cb=candidate(call,prefix,bytes);auto *owner=call->getFunction();changed.insert(owner);auto *count=cast<ConstantInt>(call->getArgOperand(0));auto *ctx=call->getArgOperand(2);outs()<<owner->getName()<<','<<cb->getName()<<','<<prefix<<','<<bytes<<','<<count->getZExtValue()<<'\n';
  IRBuilder<> entry(&*owner->getEntryBlock().getFirstInsertionPt());auto *local=entry.CreateAlloca(ArrayType::get(entry.getInt64Ty(),bytes/8),nullptr,"prefix.state");local->setAlignment(Align(8));
  auto *pre=call->getParent();auto *slow=pre->splitBasicBlock(call,"prefix.remainder");auto *done=slow->splitBasicBlock(call->getNextNode(),"prefix.done");auto *oldBranch=pre->getTerminator();
  auto *init=BasicBlock::Create(c,"prefix.init",owner,slow),*loop=BasicBlock::Create(c,"prefix.loop",owner,slow),*latch=BasicBlock::Create(c,"prefix.latch",owner,slow),*copy=BasicBlock::Create(c,"prefix.copyback",owner,slow);
  IRBuilder<> b(oldBranch);b.CreateCondBr(b.CreateICmpEQ(ctx,ConstantPointerNull::get(cast<PointerType>(ctx->getType()))),slow,init);oldBranch->eraseFromParent();
  auto copyWords=[&](Value *to,Value *from){for(uint64_t i=0;i<bytes/8;i++){auto *src=b.CreateConstGEP1_64(b.getInt64Ty(),from,i);auto *dst=b.CreateConstGEP1_64(b.getInt64Ty(),to,i);b.CreateStore(b.CreateLoad(b.getInt64Ty(),src),dst);}};
  b.SetInsertPoint(init);copyWords(local,ctx);b.CreateBr(loop);
  b.SetInsertPoint(loop);auto *index=b.CreatePHI(b.getInt32Ty(),2,"prefix.visits");index->addIncoming(b.getInt32(0),init);auto location=call->getDebugLoc();if(!location&&owner->getSubprogram())location=DILocation::get(c,owner->getSubprogram()->getLine(),0,owner->getSubprogram());b.SetCurrentDebugLocation(location);auto *visit=b.CreateCall(cb,{b.getInt32(0),local});visit->setCallingConv(cb->getCallingConv());b.CreateBr(latch);
  b.SetInsertPoint(latch);auto *next=b.CreateAdd(index,b.getInt32(1));index->addIncoming(next,latch);auto *complete=b.CreateICmpNE(visit,ConstantInt::get(visit->getType(),0));auto *branch=b.CreateCondBr(b.CreateOr(complete,b.CreateICmpUGE(next,b.getInt32(prefix))),copy,loop);auto *disable=MDNode::get(c,MDString::get(c,"llvm.loop.unroll.disable"));auto *loopid=MDNode::getDistinct(c,{nullptr,disable});loopid->replaceOperandWith(0,loopid);branch->setMetadata(LLVMContext::MD_loop,loopid);
  b.SetInsertPoint(copy);copyWords(ctx,local);b.CreateCondBr(complete,done,slow);
  auto *remaining=PHINode::Create(count->getType(),2,"prefix.remaining",&*slow->begin());remaining->addIncoming(count,pre);remaining->addIncoming(ConstantInt::get(count->getType(),count->getZExtValue()-prefix),copy);call->setArgOperand(0,remaining);
  InlineFunctionInfo info;auto result=InlineFunction(*visit,info);if(!result.isSuccess()){errs()<<result.getFailureReason()<<'\n';return 7;}
 }
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());if(mode=="ssa")pm.addPass(SROAPass(SROAOptions::ModifyCFG));pm.addPass(EarlyCSEPass());pm.addPass(GVNPass());pm.addPass(DSEPass());pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 if(verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 9;WriteBitcodeToFile(*m,out);return 0;
}
