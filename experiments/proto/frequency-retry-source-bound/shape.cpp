// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Scalar/LoopPassManager.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Utils/LCSSA.h"
#include "llvm/Transforms/Utils/LoopPeel.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SCCP.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "fixture.h"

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
// Recover a one-retry bound from a header Boolean. This recognizes a
// single-latch source recurrence, not a function name or a chosen work cap.
// Taking the latch must imply PHI=true; its next incoming value must be false.
// Peeling one iteration exposes false at the remaining header. Ordinary LLVM
// folding must remove that retry edge; no residual edge is redirected by us.
static void peelBooleanRetry(Function &f) {
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;
 pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager canon;canon.addPass(LoopSimplifyPass());canon.addPass(LCSSAPass());canon.run(f,fam);
 auto &li=fam.getResult<LoopAnalysis>(f);auto &dom=fam.getResult<DominatorTreeAnalysis>(f);auto &se=fam.getResult<ScalarEvolutionAnalysis>(f);auto &ac=fam.getResult<AssumptionAnalysis>(f);
 Loop *selected=nullptr;PHINode *flag=nullptr;
 for(auto *loop:li.getLoopsInPreorder()) {
  auto *latch=loop->getLoopLatch();auto *pre=loop->getLoopPreheader();
  auto *br=latch?dyn_cast<BranchInst>(latch->getTerminator()):nullptr;
  if(!pre || !br || !br->isConditional())continue;
  unsigned back=br->getSuccessor(0)==loop->getHeader()?0:br->getSuccessor(1)==loop->getHeader()?1:2;
  if(back==2)continue;
  for(auto &phi:loop->getHeader()->phis()) {
   if(!phi.getType()->isIntegerTy(1) || phi.getNumIncomingValues()!=2)continue;
   auto *next=dyn_cast<ConstantInt>(phi.getIncomingValueForBlock(latch));
   auto implied=isImpliedCondition(br->getCondition(),&phi,f.getParent()->getDataLayout(),back==0);
   // ValueTracking 18 does not resolve this OR-of-negated-PHI form.
   // Recognize the exact Boolean guard as an additional source proof.
   using namespace llvm::PatternMatch;Value *other=nullptr;
   bool requiresTrue=(implied && *implied) ||
     (back==1 && match(br->getCondition(),m_c_Or(m_Value(other),m_Not(m_Specific(&phi))))) ||
     (back==0 && match(br->getCondition(),m_c_And(m_Value(other),m_Specific(&phi))));
   if(!next || !next->isZero() || !requiresTrue)continue;
   if(selected)report_fatal_error("More than one one-retry candidate");selected=loop;flag=&phi;
  }
 }
 if(!selected || !canPeel(selected))report_fatal_error("No peelable Boolean retry proved");
 auto header=selected->getHeader()->getName().str(),latch=selected->getLoopLatch()->getName().str();
 outs()<<"retry_bound,"<<header<<","<<latch<<",2,backedge_requires_true,next_false,peel_1\n";
 outs()<<"retry_phi,";flag->print(outs());outs()<<"\n";
 ValueToValueMapTy map;
 if(!peelLoop(selected,1,&li,&se,dom,&ac,true,map))report_fatal_error("Boolean retry peel failed");
 fam.invalidate(f,PreservedAnalyses::none());
 FunctionPassManager cleanup;cleanup.addPass(InstCombinePass());cleanup.addPass(SCCPPass());cleanup.addPass(SimplifyCFGPass());cleanup.run(f,fam);
 auto &after=fam.getResult<LoopAnalysis>(f);
 // A residual *nested* loop would retain the retry. Each remaining scan
 // must instead be a top-level source loop after this selected peel.
 for(auto *loop:after.getLoopsInPreorder())if(loop->getParentLoop())report_fatal_error("A nested retry remains after ordinary folding");
 outs()<<"after_retry_peel,loops,"<<after.getLoopsInPreorder().size()<<"\n";
}

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses){
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();
  unsigned width=m.getDataLayout().getTypeStoreSize(type),kind=type->isPointerTy();
  if((width!=1 && width!=4 && width!=8) || (store && !type->isIntegerTy()))report_fatal_error("Unexpected frequency-resolution access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(kind)});load->replaceAllUsesWith(kind?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else b.CreateCall(writer,{address,b.getInt64(width),b.CreateZExtOrTrunc(store->getValueOperand(),u64),b.getInt64(kind)});
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}

int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("__resolve_freq");
 if(!source || source->arg_size()!=5 || !source->getReturnType()->isIntegerTy(32))return 4;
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
  DebugInfoFinder debug;debug.processModule(*m);
  for(auto *type:debug.types())if(auto *record=dyn_cast<DICompositeType>(type);record && record->getName()=="cpufreq_policy" && !record->getElements().empty()){
   outs()<<"policy_bytes,"<<record->getSizeInBits()/8<<"\n";
   for(auto *entry:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(entry))outs()<<"policy_field,"<<member->getName()<<","<<member->getOffsetInBits()/8<<"\n";
  }
  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("resolution_traced");inlineClosure(*traced);observe(*m,*traced,true);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("resolution_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;
  inlineClosure(*source);observe(*m,*source,false);if(q==2)peelBooleanRetry(*source);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"resolution_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());
  for(unsigned i=1;i<4;i++)map[source->getArg(i)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i)),b.getInt32Ty());
  map[source->getArg(4)]=b.CreateTrunc(b.CreateLShr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),3)),32),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  DominatorTree sourceDom(*f);LoopInfo sourceLoops(sourceDom);
  for(auto *loop:sourceLoops.getLoopsInPreorder()) {
   SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
   for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";
  }
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}
  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(ordinal)).str());ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned terminal=sourceLoops.getLoopsInPreorder().size()+1;unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(terminal),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(terminal),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  source->dropAllReferences();
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source || (body.getName()=="cpufreq_table_index_unsorted" && body.use_empty())))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"resolution_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
