// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InlineAsm.h"
#include "fixture.h"

#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Analysis/OptimizationRemarkEmitter.h"
#include "llvm/Transforms/Utils/UnrollLoop.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
static void inlineClosure(Function &root) {
 unsigned calls=0;
 for(;;){CallBase *selected=nullptr;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *f=call->getCalledFunction();f && !f->isDeclaration())selected=call;
 if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Cannot inline actual formatter");calls++;}
 clearDebug(root);
 SmallVector<Instruction*,16> dead;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))dead.push_back(call);
 for(auto *i:dead)i->eraseFromParent();
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager passes;passes.addPass(InstCombinePass());passes.addPass(SimplifyCFGPass());passes.run(root,fam);
 SmallVector<AllocaInst*,16> promotable;for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))promotable.push_back(a);DominatorTree dom(root);PromoteMemToReg(promotable,dom);
 outs()<<"actual_inlined_calls,"<<calls<<"\n";
}
static void expandConstants(Instruction &instruction) {
 if(auto *phi=dyn_cast<PHINode>(&instruction)){for(unsigned i=0;i<phi->getNumIncomingValues();i++)if(auto *expr=dyn_cast<ConstantExpr>(phi->getIncomingValue(i))){auto *value=expr->getAsInstruction();value->insertBefore(phi->getIncomingBlock(i)->getTerminator());expandConstants(*value);phi->setIncomingValue(i,value);}return;}
 for(unsigned i=0;i<instruction.getNumOperands();i++)if(auto *expr=dyn_cast<ConstantExpr>(instruction.getOperand(i))){auto *value=expr->getAsInstruction();value->insertBefore(&instruction);expandConstants(*value);instruction.setOperand(i,value);}
}
static void relocate(Module &m,Function &f,bool native) {
 auto &c=m.getContext();auto *old=&f.getEntryBlock();auto *entry=BasicBlock::Create(c,"fixture.regions",&f,old);IRBuilder<> b(entry);auto *anchor=b.CreateBr(old);b.SetInsertPoint(anchor);
 auto region=m.getOrInsertFunction("native_region",FunctionType::get(b.getPtrTy(),{b.getInt64Ty()},false));
 auto address=[&](unsigned off)->Value*{return native?static_cast<Value*>(b.CreateCall(region,{b.getInt64(off)})):static_cast<Value*>(ConstantExpr::getIntToPtr(b.getInt64(ADDRESS_BASE+off),b.getPtrTy()));};
 SmallVector<AllocaInst*,16> scratch;for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))scratch.push_back(a);
 unsigned total=0;for(auto *a:scratch){auto *count=dyn_cast<ConstantInt>(a->getArraySize());if(!count)report_fatal_error("Dynamic private array");unsigned size=m.getDataLayout().getTypeAllocSize(a->getAllocatedType())*count->getZExtValue();if(size!=256)report_fatal_error("Unexpected SHA schedule size");
 outs()<<"scratch,"<<a->getName()<<","<<SCRATCH_OFFSET+total<<","<<size<<"\n";a->replaceAllUsesWith(address(SCRATCH_OFFSET+total));a->eraseFromParent();total+=size;}
 if(total>SCRATCH_BYTES)report_fatal_error("Fixture private scratch exhausted");outs()<<"scratch_total,"<<total<<"\n";
 SmallVector<Instruction*,256> instructions;for(auto &bb:f)for(auto &i:bb)instructions.push_back(&i);for(auto *i:instructions)expandConstants(*i);
 for(auto &global:m.globals()) {
  unsigned off;if(global.getName()=="sha256_K")off=K_OFFSET;else continue;
  Value *pointer=address(off);unsigned used=0;for(auto &bb:f)for(auto &i:bb)for(auto &operand:i.operands())if(operand.get()==&global){operand.set(pointer);used++;}
  outs()<<"constant_fixture,"<<global.getName()<<","<<off<<","<<m.getDataLayout().getTypeAllocSize(global.getValueType())<<","<<used<<"\n";
  if(global.hasInitializer())if(auto *data=dyn_cast<ConstantDataSequential>(global.getInitializer())){outs()<<"constant_bytes,"<<global.getName();for(unsigned char v:data->getRawDataValues())outs()<<","<<unsigned(v);outs()<<"\n";}
 }
}

static void edges(Module &m,Function &f,bool native) {
 DominatorTree dom(f);LoopInfo loops(dom);auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);auto marker=m.getOrInsertFunction(native?"native_edge":"probe_edge",FunctionType::get(Type::getVoidTy(c),{u64},false));
 SmallVector<std::tuple<BasicBlock*,BasicBlock*,unsigned>,64> cuts;unsigned phase=0;
 for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)cuts.push_back({latch,loop->getHeader(),phase});}
 for(auto [latch,header,n]:cuts){outs()<<"original_edge,"<<n<<","<<latch->getName()<<","<<header->getName()<<"\n";auto *split=SplitEdge(latch,header);split->setName(("source.edge."+Twine(n)).str());IRBuilder<> b(split->getTerminator());b.CreateCall(marker,{b.getInt64(n)});}
 if(phase>64)report_fatal_error("Fixture phase counters too small");outs()<<"source_phases,"<<phase<<"\n";
}

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 auto zero=m.getOrInsertFunction(native?"native_zero":"probe_zero",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64},false));
 SmallVector<Instruction*,32> access;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i)||isa<MemSetInst>(i))access.push_back(&i);
 for(auto *i:access) {
  if(auto *set=dyn_cast<MemSetInst>(i)){auto *value=dyn_cast<ConstantInt>(set->getValue());auto *size=dyn_cast<ConstantInt>(set->getLength());if(!value || !value->isZero() || !size || size->getZExtValue()!=256 || set->isVolatile())report_fatal_error("Unexpected source bulk initialization");IRBuilder<> b(set);b.CreateCall(zero,{b.CreatePtrToInt(set->getDest(),u64),b.getInt64(256)});set->eraseFromParent();continue;}
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=2 && width!=4 && width!=8)report_fatal_error("Unexpected RTC-format access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else {auto *value=store->getValueOperand();b.CreateCall(writer,{address,b.getInt64(width),type->isPointerTy()?b.CreatePtrToInt(value,u64):b.CreateZExtOrTrunc(value,u64),b.getInt64(type->isPointerTy())});}
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Only exact constant source trip counts are eligible; never bound the outer loop.
static void unrollInner(Function &f,unsigned variant) {
 if(variant<2)return;
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 unsigned count=0;
 for(;;){
  auto &li=fam.getResult<LoopAnalysis>(f);auto &se=fam.getResult<ScalarEvolutionAnalysis>(f);auto &dom=fam.getResult<DominatorTreeAnalysis>(f);auto &ac=fam.getResult<AssumptionAnalysis>(f);auto &tti=fam.getResult<TargetIRAnalysis>(f);auto &ore=fam.getResult<OptimizationRemarkEmitterAnalysis>(f);
  Loop *selected=nullptr;unsigned trips=0;
  for(auto *loop:li.getLoopsInPreorder())if(loop->getParentLoop() && loop->getSubLoops().empty()){
   unsigned n=se.getSmallConstantTripCount(loop);if(n==2 || n==6 || (variant==2 && n==8)){selected=loop;trips=n;break;}
  }
  if(!selected)break;
  outs()<<"source_bound,"<<selected->getHeader()->getName()<<","<<trips<<"\n";
  // UnrollLoop expects exit uses in loop-closed SSA. Preserve their
  // last-iteration definitions rather than retaining the first round group.
  formLCSSARecursively(*selected,dom,&li,&se);
  if(!selected->isLCSSAForm(dom))report_fatal_error("Selected source loop is not in loop-closed SSA");
  UnrollLoopOptions options{trips,true,false,false,false,true};
  if(UnrollLoop(selected,options,&li,&se,&dom,&ac,&tti,&ore,true)!=LoopUnrollResult::FullyUnrolled)report_fatal_error("Exact inner source bound failed full unrolling");
  fam.invalidate(f,PreservedAnalyses::none());count++;
 }
 if(count!=(variant==2?3u:2u))report_fatal_error("Expected fixed input/schedule/round source bounds");
 FunctionPassManager clean;clean.addPass(InstCombinePass());clean.addPass(SimplifyCFGPass());clean.run(f,fam);
 auto &remaining=fam.getResult<LoopAnalysis>(f);outs()<<"full_unrolled_inner_loops,"<<count<<",remaining,"<<remaining.getLoopsInPreorder().size()<<"\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("sha256_blocks_generic");
 if(!source || source->arg_size()!=3 || !source->getReturnType()->isVoidTy())return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="probe_write" && f.getName()!="event" && f.getName()!="probe_edge" && f.getName()!="probe_zero" && f.getName()!="byte_read" && f.getName()!="byte_write" && f.getName()!="zero_words"){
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
  for(StringRef name:{"struct.sha256_block_state"})if(auto *record=StructType::getTypeByName(c,name)) {
   auto *layout=m->getDataLayout().getStructLayout(record);outs()<<"layout,"<<name<<","<<layout->getSizeInBytes()<<"\n";
   for(unsigned i=0;i<record->getNumElements();i++)outs()<<"field,"<<name<<","<<i<<","<<layout->getElementOffset(i)<<"\n";
  }
  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  if(auto *g=m->getGlobalVariable("sha256_K",true)){g->setLinkage(GlobalValue::ExternalLinkage);g->setVisibility(GlobalValue::DefaultVisibility);}
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("sha256_blocks_traced");inlineClosure(*traced);relocate(*m,*traced,true);edges(*m,*traced,true);observe(*m,*traced,true);if(q)unrollInner(*traced,q);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("sha256_blocks_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q>3)return 5;
  inlineClosure(*source);relocate(*m,*source,false);edges(*m,*source,false);observe(*m,*source,false);unrollInner(*source,q);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"sha256_blocks_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<3;i++){auto *v=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i));map[source->getArg(i)]=i<2?b.CreateIntToPtr(v,b.getPtrTy()):v;}
  SmallVector<ReturnInst*,4> sourceReturns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,sourceReturns);SmallVector<ReturnInst*,4> returns;for(auto *ret:sourceReturns){IRBuilder<> at(ret);returns.push_back(at.CreateRet(at.getInt64(0)));ret->eraseFromParent();}b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  DominatorTree sourceDom(*f);LoopInfo sourceLoops(sourceDom);
  for(auto *loop:sourceLoops.getLoopsInPreorder()) {
   SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
   for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";
  }

  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(ordinal)).str());ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && &body!=f && body.getName()!="probe_read" && body.getName()!="probe_write" && body.getName()!="event" && body.getName()!="probe_edge" && body.getName()!="probe_zero" && body.getName()!="byte_read" && body.getName()!="byte_write" && body.getName()!="zero_words")erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"sha256_blocks_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
