// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/IR/InlineAsm.h"

static bool frameOffset(Value *v,Function &f,int64_t &offset) {
 return v->getType()->isPointerTy() && GetPointerBaseWithConstantOffset(v,offset,f.getParent()->getDataLayout())==f.getArg(0);
}
static void rematerializeFrame(Function &f) {
 SmallVector<std::pair<Instruction*,int64_t>,32> values;
 for(auto &bb:f)for(auto &i:bb){int64_t offset=0;if(frameOffset(&i,f,offset))values.push_back({&i,offset});}
 for(auto [i,offset]:values) {
  SmallVector<Use*,16> uses;for(auto &use:i->uses())uses.push_back(&use);
  for(auto *use:uses) {
   auto *user=cast<Instruction>(use->getUser());Instruction *point=user;
   if(auto *phi=dyn_cast<PHINode>(user))point=phi->getIncomingBlock(use->getOperandNo())->getTerminator();
   IRBuilder<> b(point);use->set(b.CreateGEP(b.getInt8Ty(),f.getArg(0),b.getInt64(offset)));
  }
  if(i->use_empty())i->eraseFromParent();
 }
}
static unsigned frameCut(Module &m,Function &f,bool split) {
 clearDebug(f);auto &c=m.getContext();DominatorTree dom(f);LoopInfo loops(dom);
 TargetLibraryInfoImpl library(Triple(m.getTargetTriple()));TargetLibraryInfo tli(library);AssumptionCache assumptions(f);ScalarEvolution evolution(f,tli,assumptions,dom,loops);
 SmallVector<std::pair<BasicBlock*,BasicBlock*>,4> edges;SmallVector<BasicBlock*,4> headers;
 SmallVector<Loop*,4> cuts;unsigned bounded=0;
 for(auto *loop:loops.getLoopsInPreorder()) {
  unsigned maximum=evolution.getSmallConstantMaxTripCount(loop);
  if(maximum && maximum<=64){bounded++;outs()<<"retained_bound,"<<maximum<<"\n";continue;}
  cuts.push_back(loop);
  headers.push_back(loop->getHeader());SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
 }
 auto *oldEntry=&f.getEntryBlock();auto *anchor=oldEntry->getTerminator();
 SmallVector<AllocaInst*,8> locals;SmallVector<Instruction*,16> lifetimes;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *a=dyn_cast<AllocaInst>(&i))locals.push_back(a);
  if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))lifetimes.push_back(&i);
 }
 for(auto *i:lifetimes)i->eraseFromParent();
 unsigned localSlots=0;IRBuilder<> reserve(anchor);
 for(auto *a:locals) {
  if(!isa<ConstantInt>(a->getArraySize()) || !cast<ConstantInt>(a->getArraySize())->isOne())report_fatal_error("Dynamic local allocation unsupported");
  unsigned bytes=m.getDataLayout().getTypeAllocSize(a->getAllocatedType());
  if(a->getAlign().value()>8)report_fatal_error("Local alignment exceeds scalar record alignment");
  auto *area=reserve.CreateGEP(reserve.getInt8Ty(),f.getArg(0),reserve.getInt64((6+localSlots)*8));
  a->replaceAllUsesWith(area);localSlots+=(bytes+7)/8;a->eraseFromParent();
 }
 rematerializeFrame(f);
 SmallVector<Instruction*,64> values;SmallVector<PHINode*,16> phis;
 auto crossesResume=[&](Instruction &i){for(auto *loop:cuts)if(!loop->contains(i.getParent()) && dom.dominates(i.getParent(),loop->getHeader()))return true;return false;};
 if(split) {
  for(auto &bb:f)for(auto &i:bb) {
   if(auto *phi=dyn_cast<PHINode>(&i)){for(auto *header:headers)if(phi->getParent()==header)phis.push_back(phi);}
   else if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
    if(!crossesResume(i))continue;
    int64_t offset=0;if(frameOffset(&i,f,offset))continue;
    bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && (use->getParent()!=&bb || isa<PHINode>(use)))cross=true;
    if(cross)values.push_back(&i);
   }
  }
  for(auto *i:values)DemoteRegToStack(*i,false,anchor);for(auto *phi:phis)DemotePHIToStack(phi,anchor);
  values.clear();
  for(auto &bb:f)for(auto &i:bb)if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
   if(!crossesResume(i))continue;
   int64_t offset=0;if(frameOffset(&i,f,offset))continue;
   bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && use->getParent()!=&bb)cross=true;
   if(cross)values.push_back(&i);
  }
  for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 }
 SmallVector<AllocaInst*,64> spills;for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))spills.push_back(a);
 unsigned slots=6+localSlots+spills.size();if(slots>128)report_fatal_error("Fixture record capacity exceeded");
 auto *entry=BasicBlock::Create(c,"resume.guard",&f,oldEntry);IRBuilder<> guard(entry);
 auto *dispatchBlock=BasicBlock::Create(c,"resume.dispatch",&f,oldEntry),*nullState=BasicBlock::Create(c,"null.state",&f);
 IRBuilder<> nullReturn(nullState);nullReturn.CreateRet(nullReturn.getInt64(2));
 guard.CreateCondBr(guard.CreateICmpEQ(f.getArg(0),ConstantPointerNull::get(guard.getPtrTy())),nullState,dispatchBlock);
 IRBuilder<> b(dispatchBlock);SmallVector<Value*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),i));
 for(unsigned n=0;n<spills.size();n++) {
  auto *a=spills[n];auto *type=a->getAllocatedType();if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))report_fatal_error("Unsupported carried value");
  SmallVector<Instruction*,16> users;for(auto *user:a->users())users.push_back(cast<Instruction>(user));
  for(auto *use:users) {
   IRBuilder<> at(use);
   if(auto *load=dyn_cast<LoadInst>(use)) {Value *v=at.CreateLoad(at.getInt64Ty(),fields[6+localSlots+n]);if(type->isPointerTy())v=at.CreateIntToPtr(v,type);else if(type!=at.getInt64Ty())v=at.CreateTrunc(v,type);load->replaceAllUsesWith(v);load->eraseFromParent();}
   else if(auto *store=dyn_cast<StoreInst>(use)) {Value *v=store->getValueOperand();if(type->isPointerTy())v=at.CreatePtrToInt(v,at.getInt64Ty());else if(type!=at.getInt64Ty())v=at.CreateZExt(v,at.getInt64Ty());at.CreateStore(v,fields[6+localSlots+n]);store->eraseFromParent();}
   else report_fatal_error("Unexpected spill use");
  }a->eraseFromParent();
 }
 auto *complete=BasicBlock::Create(c,"already.complete",&f);IRBuilder<> done(complete);done.CreateRet(done.getInt64(1));
 auto *invalid=BasicBlock::Create(c,"invalid.phase",&f);IRBuilder<> bad(invalid);bad.CreateRet(bad.getInt64(2));
 auto *dispatch=b.CreateSwitch(b.CreateLoad(b.getInt64Ty(),fields[4]),invalid,headers.size()+2);
 dispatch->addCase(b.getInt64(0),oldEntry);dispatch->addCase(b.getInt64(split?headers.size()+1:1),complete);
 if(split)for(unsigned n=0;n<headers.size();n++)dispatch->addCase(b.getInt64(n+1),headers[n]);
 if(split)for(auto [latch,header]:edges) {
  auto *pending=BasicBlock::Create(c,"pending",&f);IRBuilder<> at(pending);unsigned phase=1;while(headers[phase-1]!=header)phase++;
  at.CreateStore(at.getInt64(phase),fields[4]);at.CreateRet(at.getInt64(0));
  auto *term=latch->getTerminator();for(unsigned n=0;n<term->getNumSuccessors();n++)if(term->getSuccessor(n)==header)term->setSuccessor(n,pending);
 }
 SmallVector<ReturnInst*,8> returns;
 for(auto &bb:f)if(&bb!=complete && &bb!=invalid && &bb!=nullState && !bb.getName().starts_with("pending"))if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
 for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),fields[5]);at.CreateStore(at.getInt64(split?headers.size()+1:1),fields[4]);ret->setOperand(0,at.getInt64(1));}
 rematerializeFrame(f);f.setMetadata("ebpfos.source.value-abi",nullptr);f.setAttributes(AttributeList());f.addFnAttr(Attribute::NoInline);describe(m,f,slots);
 DominatorTree after(f);LoopInfo remaining(after);if(split && remaining.getLoopsInPreorder().size()!=bounded)report_fatal_error("Unexpected loop count after cutting");
 outs()<<"slots,bytes,source_loops,remaining_loops,local_slots,spills\n"<<slots<<","<<slots*8<<","<<loops.getLoopsInPreorder().size()<<","<<remaining.getLoopsInPreorder().size()<<","<<localSlots<<","<<spills.size()<<"\n";
 return slots;
}
static void inlineCalls(Function &f) {
 for(;;){CallInst *selected=nullptr;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction() && !call->getCalledFunction()->isDeclaration())selected=call;
  if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Real source callee could not inline");}
 clearDebug(f);
}
static void observeLoads(Module &m,Function &f,bool native) {
 auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);auto callee=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,32> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && !isa<AllocaInst>(getUnderlyingObject(load->getPointerOperand()))) {
  int64_t offset=0;if(!native && frameOffset(load->getPointerOperand(),f,offset))continue;
  loads.push_back(load);
 }
 for(auto *load:loads){auto *type=load->getType();bool pointer=type->isPointerTy();unsigned width=m.getDataLayout().getTypeStoreSize(type);if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected source load width");
  IRBuilder<> b(load);Value *v=b.CreateCall(callee,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(pointer)});if(pointer)v=b.CreateIntToPtr(v,type);else if(type!=u64)v=b.CreateTrunc(v,type);load->replaceAllUsesWith(v);load->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("prb_next_reserve_seq");if(!source || source->arg_size()!=1)return 4;
 StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("sequence_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);
  inlineCalls(*traced);observeLoads(*m,*traced,true);
  source->setName("sequence_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*source);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,quantum?"sequence_step":"sequence_original",*m);
  auto *capture=BasicBlock::Create(c,"capture",f);IRBuilder<> b(capture);ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getPtrTy());SmallVector<ReturnInst*,4> returns;
  CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);inlineCalls(*f);
  // Observe before changing local storage, so genuine local accesses remain
  // direct typed frame accesses rather than diagnostic source reads.
  observeLoads(*m,*f,false);unsigned slots=frameCut(*m,*f,quantum!=0);
  // Cloning copies the kernel source's hidden visibility. Publish the actual
  // record prototype so the verifier checks this step independently.
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);
  auto *selected=quantum>1?group(*m,*f,quantum,slots):f;
  source->eraseFromParent();for(StringRef name:{"desc_read_finalized_seq","desc_read"}){auto *old=m->getFunction(name);if(old && old->use_empty())old->eraseFromParent();}
  auto *store=m->getGlobalVariable("storage");if(!store)report_fatal_error("Diagnostic storage missing");
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"sequence_entry",*m);entry->setSection("tc");auto *bb=BasicBlock::Create(c,"entry",entry);b.SetInsertPoint(bb);
  auto addr=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),store,n);};
  auto *base=addr(128);b.CreateStore(b.CreatePtrToInt(base,b.getInt64Ty()),addr(1));b.CreateStore(b.CreatePtrToInt(addr(134),b.getInt64Ty()),addr(129));b.CreateStore(b.CreatePtrToInt(addr(146),b.getInt64Ty()),addr(130));
  b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{addr(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  for(auto &fn:*m)for(auto &block:fn)for(auto &i:block)if(auto *call=dyn_cast<CallInst>(&i);call && call->isInlineAsm()) {
   auto *assembly=cast<InlineAsm>(call->getCalledOperand());if(!assembly->getAsmString().empty())report_fatal_error("Non-empty assembly requires the real instruction lowering");
   call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),"","~{memory}",true));
  }
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 } else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);
}
