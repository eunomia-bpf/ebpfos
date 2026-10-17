// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../../loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "fixture.h"
#include "selective-cut.h"
#include "local-values.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/Passes/PassBuilder.h"

static void inlineClosure(Function &root) {
 unsigned calls=0;
 for (;;) {
  CallBase *selected=nullptr;
  for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration())selected=call;
  if(!selected)break;
  InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Real helper cannot inline");calls++;
 }
 clearDebug(root);SmallVector<AllocaInst*,8> allocas;
 for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))allocas.push_back(a);
 DominatorTree dom(root);PromoteMemToReg(allocas,dom);
 for(auto &bb:root)for(auto &i:bb)if(isa<AllocaInst>(i))report_fatal_error("Source external store or unpromoted local remains");
 outs()<<"inlined_calls,"<<calls<<"\npromoted_locals,"<<allocas.size()<<"\n";
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> access;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i)||isa<MemSetInst>(i))access.push_back(&i);
 for(auto *i:access) {
  if(auto *zero=dyn_cast<MemSetInst>(i)) {
   auto *length=dyn_cast<ConstantInt>(zero->getLength()),*value=dyn_cast<ConstantInt>(zero->getValue());if(!length || length->getZExtValue()!=9 || !value || !value->isZero())report_fatal_error("Unexpected source initialization");
   IRBuilder<> b(zero);b.CreateCall(writer,{b.CreatePtrToInt(zero->getDest(),u64),b.getInt64(9),b.getInt64(0),b.getInt64(0)});zero->eraseFromParent();continue;
  }
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=2 && width!=4 && width!=8)report_fatal_error("Unexpected keyboard access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else {auto *value=store->getValueOperand();b.CreateCall(writer,{address,b.getInt64(width),type->isPointerTy()?b.CreatePtrToInt(value,u64):b.CreateZExtOrTrunc(value,u64),b.getInt64(type->isPointerTy())});}
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Normalize a scaled induction guard only after proving its no-wrap
// reachable range from the source entry edge and the guarded backedge.
static void normalizeScaledGuard(Function &f) {
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;
 pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 auto &li=fam.getResult<LoopAnalysis>(f);auto &dt=fam.getResult<DominatorTreeAnalysis>(f);auto &lvi=fam.getResult<LazyValueAnalysis>(f);unsigned changed=0;
 for(auto *loop:li.getLoopsInPreorder()) {
  auto *header=loop->getHeader(),*latch=loop->getLoopLatch();if(!latch)continue;
  auto *br=dyn_cast<BranchInst>(header->getTerminator());if(!br || !br->isConditional() || !loop->contains(br->getSuccessor(0)) || loop->contains(br->getSuccessor(1)) || !dt.dominates(br->getSuccessor(0),latch))continue;
  auto *cmp=dyn_cast<ICmpInst>(br->getCondition());if(!cmp || cmp->getPredicate()!=ICmpInst::ICMP_ULT)continue;
  auto *scaled=dyn_cast<BinaryOperator>(cmp->getOperand(0));auto *limit=dyn_cast<ConstantInt>(cmp->getOperand(1));if(!scaled || scaled->getOpcode()!=Instruction::Shl || !limit)continue;
  auto *shift=dyn_cast<ConstantInt>(scaled->getOperand(1));auto *next=dyn_cast<BinaryOperator>(scaled->getOperand(0));if(!shift || !next || next->getOpcode()!=Instruction::Add)continue;
  auto *phi=dyn_cast<PHINode>(next->getOperand(0));auto *one=dyn_cast<ConstantInt>(next->getOperand(1));if(!phi || !one || !one->isOne() || phi->getParent()!=header || next->getParent()!=header || phi->getNumIncomingValues()!=2)continue;
  int back=phi->getBasicBlockIndex(latch);if(back<0 || phi->getIncomingValue(back)!=next)continue;
  unsigned outside=1-unsigned(back);auto *pred=phi->getIncomingBlock(outside);if(loop->contains(pred))continue;
  unsigned width=phi->getType()->getIntegerBitWidth();uint64_t amount=shift->getZExtValue();APInt cap=limit->getValue();if(!amount || amount>=width || cap.isZero() || cap.countTrailingZeros()<amount)continue;
  APInt bound=cap.lshr(amount);if(bound.isZero() || bound.isMaxValue())continue;
  auto initial=lvi.getConstantRange(phi->getIncomingValue(outside),pred->getTerminator(),false);
  outs()<<"guard_entry_range,"<<header->getName()<<",";initial.print(outs());outs()<<"\n";
  if(initial.isEmptySet() || !ConstantRange(APInt(width,0),bound).contains(initial))report_fatal_error("Entry range does not justify unscaled guard");
  // Induction: phi < bound initially. Thus next is in [1,bound], its
  // shift is <= cap without wrap, and the true guard restores phi < bound.
  // Every backedge passes that true guard. Replace, do not add, a predicate.
  cmp->setOperand(0,next);cmp->setOperand(1,ConstantInt::get(phi->getType(),bound));changed++;
  outs()<<"normalized_guard,"<<header->getName()<<","<<width<<","<<amount<<","<<cap<<","<<bound<<","<<initial.getUnsignedMin()<<","<<initial.getUnsignedMax()<<"\n";
 }
 if(changed!=1)report_fatal_error("Expected one justified scaled induction guard");
 if(verifyFunction(f,&errs()))report_fatal_error("Invalid normalized guard");
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("do_compute_shiftstate");
 if(!source || source->arg_size()!=0 || !source->getReturnType()->isVoidTy())return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="probe_write" && f.getName()!="event"){
  clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  for(auto &bb:*source)for(auto &instruction:bb)if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction)){
   APInt offset(64,0);outs()<<"source_gep,";gep->print(outs());outs()<<"\n";
   if(gep->accumulateConstantOffset(m->getDataLayout(),offset))outs()<<"byte_offset,"<<offset.getSExtValue()<<"\n";
  }
  for(StringRef name:{"shift_state","shift_down","key_maps","key_down"}) {
   auto *g=m->getGlobalVariable(name,true);if(!g)report_fatal_error("Source global missing");outs()<<"global,"<<name<<","<<m->getDataLayout().getTypeAllocSize(g->getValueType())<<"\n";
  }
  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  for(StringRef name:{"shift_state","shift_down","key_maps","key_down"}) {
   auto *g=m->getGlobalVariable(name,true);if(!g)report_fatal_error("Source global missing");g->setInitializer(nullptr);g->setLinkage(GlobalValue::ExternalLinkage);g->setVisibility(GlobalValue::DefaultVisibility);
  }

  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("shift_compute_traced");inlineClosure(*traced);observe(*m,*traced,true);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("shift_compute_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;
  for(auto [name,offset]:std::vector<std::pair<StringRef,unsigned>>{{"shift_state",SHIFT_OFFSET},{"shift_down",COUNTER_OFFSET},{"key_maps",MAPS_OFFSET},{"key_down",BITMAP_OFFSET}}) {
   auto *g=m->getGlobalVariable(name,true);if(!g)report_fatal_error("Source global missing");g->replaceAllUsesWith(ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),ADDRESS_BASE+offset),PointerType::getUnqual(c)));g->eraseFromParent();
  }
  inlineClosure(*source);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"shift_compute_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  DominatorTree sourceDom(*f);LoopInfo sourceLoops(sourceDom);
  for(auto *loop:sourceLoops.getLoopsInPreorder()) {
   SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
   for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";
  }
  for(auto *&ret:returns){IRBuilder<> at(ret);auto *replacement=at.CreateRet(at.getInt64(0));ret->eraseFromParent();ret=replacement;}
  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(ordinal)).str());ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned terminal=sourceLoops.getLoopsInPreorder().size()+1;unsigned slots=6;
  if(q){slots=cutSelected(*m,*f,true);localSpillValues(*m,*f,slots,1);if(q==2)normalizeScaledGuard(*f);}
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(terminal),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(terminal),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");
  source->dropAllReferences();
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source || (body.getName()=="_find_next_bit" && body.use_empty())))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"shift_compute_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
