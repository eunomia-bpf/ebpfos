// SPDX-License-Identifier: GPL-2.0-only
// Color child records only for calls that cannot reach each other.
#include "llvm/Analysis/CFG.h"
struct ChildStep {Function *step;unsigned slots,outputArg;};
struct ChildFrame {Function *source;ChildStep child;SmallVector<GetElementPtrInst*,4> bases;BasicBlock *poll,*check;};
static unsigned writableArgument(Function &source) {
 unsigned result=~0u;for(auto &arg:source.args())if(arg.getType()->isPointerTy() && arg.hasAttribute(Attribute::WriteOnly)){if(result!=~0u)report_fatal_error("Multiple output arguments unsupported here");result=arg.getArgNo();}
 if(result==~0u)report_fatal_error("No source output argument");unsigned stores=0,bits=0;
 for(auto &bb:source)for(auto &i:bb)if(auto *store=dyn_cast<StoreInst>(&i)){if(getUnderlyingObject(store->getPointerOperand())!=source.getArg(result))continue;auto *type=store->getValueOperand()->getType();if(!type->isIntegerTy() || (type->getIntegerBitWidth()!=32 && type->getIntegerBitWidth()!=64))report_fatal_error("Unsupported output access");if(bits && bits!=type->getIntegerBitWidth())report_fatal_error("Mixed output widths");bits=type->getIntegerBitWidth();stores++;}
 if(!stores)report_fatal_error("No source output store");outs()<<"source_output,"<<result<<","<<stores<<","<<bits/8<<"\n";return result;
}
static unsigned argumentSlot(unsigned n){return n<3?n+1:6+n-3;}
static Function *captureStep(Module &m,Function &source,StringRef name,unsigned outputArg) {
 auto &c=m.getContext();auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c),PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,name,m);
 if(source.arg_size()>4)report_fatal_error("Record argument header capacity");IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
 for(auto &arg:source.args()) {
  if(arg.getArgNo()==outputArg){map[&arg]=f->getArg(1);continue;}
  Value *v=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),argumentSlot(arg.getArgNo())));
  if(arg.getType()->isPointerTy())v=b.CreateIntToPtr(v,arg.getType());else if(arg.getType()->isIntegerTy())v=b.CreateZExtOrTrunc(v,arg.getType());else report_fatal_error("Unsupported call argument");map[&arg]=v;
 }
 SmallVector<ReturnInst*,8> returns;CloneFunctionInto(f,&source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source.getEntryBlock()]));
 for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExtOrTrunc(ret->getReturnValue(),at.getInt64Ty()));}
 clearDebug(*f);f->setAttributes(AttributeList());f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);return f;
}
static void observeCalls(Module &m,Function &f,Function &callee,bool native,unsigned level) {
 auto *u64=Type::getInt64Ty(m.getContext());auto observer=m.getOrInsertFunction(native?"native_call":"probe_call",FunctionType::get(u64,{u64,u64,u64,u64},false));SmallVector<CallBase*,4> calls;
 for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==&callee)calls.push_back(call);
 unsigned site=level;for(auto *call:calls){IRBuilder<> b(call);b.CreateCall(observer,{b.getInt64(site++),b.CreatePtrToInt(call->getArgOperand(0),u64),b.CreateZExtOrTrunc(call->getArgOperand(1),u64),call->arg_size()==4?b.CreateZExtOrTrunc(call->getArgOperand(3),u64):b.getInt64(0)});}
}
static unsigned lowerChildCalls(Module &m,Function &parent,const DenseMap<Function*,ChildStep> &children,bool restoreStatus,unsigned localWords,bool reuseExclusive) {
 SmallVector<CallBase*,4> calls;for(auto &bb:parent)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && children.count(call->getCalledFunction()))calls.push_back(call);
 // Use the original caller graph before inserting polling loops. A false
 // result in both directions means no invocation can execute both sites.
 DominatorTree dom(parent);LoopInfo loops(dom);
 SmallVector<unsigned,4> colors;unsigned colorCount=0;
 for(unsigned n=0;n<calls.size();n++){
  unsigned selected=colorCount;
  if(reuseExclusive)for(unsigned color=0;color<colorCount;color++){
   bool compatible=true;for(unsigned k=0;k<n;k++)if(colors[k]==color){
    compatible&=calls[k]->getCalledFunction()==calls[n]->getCalledFunction() &&
     !isPotentiallyReachable(calls[k],calls[n],nullptr,&dom,&loops) &&
     !isPotentiallyReachable(calls[n],calls[k],nullptr,&dom,&loops);
   }
   if(compatible){selected=color;break;}
  }
  if(selected==colorCount)colorCount++;colors.push_back(selected);
 }
 for(unsigned a=0;a<calls.size();a++)for(unsigned b=a+1;b<calls.size();b++)outs()<<"exclusive_pair,"<<parent.getName()<<","<<a<<","<<b<<","<<isPotentiallyReachable(calls[a],calls[b],nullptr,&dom,&loops)<<","<<isPotentiallyReachable(calls[b],calls[a],nullptr,&dom,&loops)<<","<<(calls[a]->getCalledFunction()==calls[b]->getCalledFunction())<<","<<(colors[a]==colors[b])<<"\n";
 SmallVector<std::pair<BasicBlock*,BasicBlock*>,4> returnedEdges;
 SmallVector<ChildFrame,4> frames;SmallVector<BasicBlock*,4> protocolFailures;
 for(auto *call:calls) {
  auto *source=call->getCalledFunction();auto child=children.lookup(source);unsigned site=frames.size();frames.push_back({source,child,{},nullptr,nullptr});auto &frame=frames.back();
  auto *initial=call->getParent();auto *after=initial->splitBasicBlock(call,"call.return");initial->getTerminator()->eraseFromParent();
  auto *poll=BasicBlock::Create(m.getContext(),"child.poll",&parent,after),*pending=BasicBlock::Create(m.getContext(),"child.pending",&parent,after),*check=BasicBlock::Create(m.getContext(),"child.check",&parent,after),*failed=BasicBlock::Create(m.getContext(),"child.failed",&parent,after);
  frame.poll=poll;frame.check=check;IRBuilder<> b(initial);auto base=[&](){auto *g=cast<GetElementPtrInst>(b.CreateConstGEP1_64(b.getInt64Ty(),parent.getArg(0),16384+site));frame.bases.push_back(g);return g;};
  auto *initBase=base();unsigned clearStores=0,argumentStores=0;
  auto found=initSummaries.find(child.step);if(found==initSummaries.end())report_fatal_error("Missing child initialization summary");
  for(unsigned n=0;n<child.slots;n++){
   bool supplied=false;for(unsigned arg=0;arg<call->arg_size();arg++)if(arg!=child.outputArg && argumentSlot(arg)==n)supplied=true;
   bool required=false;for(unsigned byte=n*8;byte<(n+1)*8;byte++)required|=found->second.needed[byte];
   if(!MinimalInitialization || (required && !supplied)){auto *store=b.CreateStore(b.getInt64(n==5?0xdeadbeef:0),b.CreateConstGEP1_64(b.getInt64Ty(),initBase,n));store->setMetadata("prototype.initializer",MDNode::get(m.getContext(),{}));clearStores++;}
  }
  for(unsigned arg=0;arg<call->arg_size();arg++)argumentStores+=arg!=child.outputArg;
  outs()<<"child_initialization,"<<parent.getName()<<","<<source->getName()<<","<<site<<","<<child.slots<<","<<clearStores<<","<<argumentStores<<","<<MinimalInitialization<<"\n";
  for(unsigned n=0;n<call->arg_size();n++){if(n==child.outputArg)continue;Value *v=call->getArgOperand(n);if(v->getType()->isPointerTy())v=b.CreatePtrToInt(v,b.getInt64Ty());else v=b.CreateZExtOrTrunc(v,b.getInt64Ty());b.CreateStore(v,b.CreateConstGEP1_64(b.getInt64Ty(),initBase,argumentSlot(n)));}
  b.CreateBr(poll);b.SetInsertPoint(poll);auto *status=b.CreateCall(child.step,{base(),call->getArgOperand(child.outputArg)});b.CreateCondBr(b.CreateICmpEQ(status,b.getInt64(0)),pending,check);
  b.SetInsertPoint(pending);b.CreateBr(poll);
  b.SetInsertPoint(check);b.CreateCondBr(b.CreateICmpEQ(status,b.getInt64(1)),after,failed);returnedEdges.push_back({check,after});b.SetInsertPoint(failed);b.CreateRet(b.getInt64(2));protocolFailures.push_back(failed);
  b.SetInsertPoint(call);Value *answer=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),base(),5));if(call->getType()->isPointerTy())answer=b.CreateIntToPtr(answer,call->getType());else answer=b.CreateZExtOrTrunc(answer,call->getType());  call->replaceAllUsesWith(answer);call->eraseFromParent();
 }
 unsigned own=cut(m,parent,localWords,returnedEdges),total=own;
 // The existing cut translates source value returns into completion. Restore
 // these compiler-generated protocol failures as status returns, without
 // storing a false source result or completion phase.
 if(restoreStatus)for(auto *bb:protocolFailures){auto *ret=cast<ReturnInst>(bb->getTerminator());SmallVector<Instruction*,4> stores;for(auto &i:*bb)if(&i!=ret){if(!isa<StoreInst>(i))report_fatal_error("Unexpected protocol failure instruction");stores.push_back(&i);}if(stores.size()!=2)report_fatal_error("Unexpected source-return translation");for(auto *i:stores)i->eraseFromParent();ret->setOperand(0,ConstantInt::get(Type::getInt64Ty(m.getContext()),2));}
 for(auto &bb:parent)if(auto *sw=dyn_cast<SwitchInst>(bb.getTerminator()))for(auto item:sw->cases()) {
  for(auto &frame:frames)if(item.getCaseSuccessor()==frame.poll)outs()<<"call_parent_phase,"<<frame.source->getName()<<","<<item.getCaseValue()->getZExtValue()<<"\n";
  for(auto edge:returnedEdges)if(item.getCaseSuccessor()==edge.second)outs()<<"call_return_phase,"<<item.getCaseValue()->getZExtValue()<<"\n";
  auto *dest=item.getCaseSuccessor();if(dest->size()==1)if(auto *ret=dyn_cast<ReturnInst>(dest->getTerminator()))if(auto *v=dyn_cast<ConstantInt>(ret->getReturnValue());v && v->equalsInt(1))outs()<<"parent_done_phase,"<<item.getCaseValue()->getZExtValue()<<"\n";
 }
 SmallVector<unsigned,4> offsets(colorCount,~0u);
 for(unsigned n=0;n<frames.size();n++){
  auto &frame=frames[n];unsigned color=colors[n];if(offsets[color]==~0u){offsets[color]=total;total+=frame.child.slots;}
  for(auto *g:frame.bases)g->setOperand(1,ConstantInt::get(Type::getInt64Ty(m.getContext()),offsets[color]));
  frame.check->getTerminator()->setMetadata("prototype.child.complete",MDNode::get(m.getContext(),{MDString::get(m.getContext(),frame.child.step->getName()),ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(m.getContext()),offsets[color]*8))}));
  outs()<<"call_frame,"<<frame.source->getName()<<","<<offsets[color]*8<<","<<frame.child.slots*8<<"\n";
  outs()<<"frame_color,"<<parent.getName()<<","<<n<<","<<color<<","<<offsets[color]*8<<"\n";
 }
 outs()<<"frame_colors,"<<parent.getName()<<","<<frames.size()<<","<<colorCount<<"\n";
 clearDebug(parent);describe(m,parent,total);outs()<<"parent_layout,"<<own*8<<","<<total*8<<","<<frames.size()<<"\n";return total;
}
