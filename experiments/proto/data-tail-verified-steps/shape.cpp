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
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
static void inlineClosure(Function &root) {
 unsigned calls=0;
 for(;;){CallBase *selected=nullptr;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *f=call->getCalledFunction();f && !f->isDeclaration() && f->getName()!="probe_cas")selected=call;
 if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Cannot inline actual ACPI global lock flag update");calls++;}
 clearDebug(root);
 SmallVector<Instruction*,16> dead;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))dead.push_back(call);
 for(auto *i:dead)i->eraseFromParent();
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager passes;passes.addPass(InstCombinePass());passes.addPass(SimplifyCFGPass());passes.addPass(SROAPass(SROAOptions::ModifyCFG));passes.addPass(InstCombinePass());passes.addPass(SimplifyCFGPass());passes.run(root,fam);
 SmallVector<AllocaInst*,16> promotable;for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))promotable.push_back(a);DominatorTree dom(root);PromoteMemToReg(promotable,dom);
 outs()<<"actual_inlined_calls,"<<calls<<"\n";
}
static void expandConstants(Instruction &instruction) {
 if(auto *phi=dyn_cast<PHINode>(&instruction)){for(unsigned i=0;i<phi->getNumIncomingValues();i++)if(auto *expr=dyn_cast<ConstantExpr>(phi->getIncomingValue(i))){auto *value=expr->getAsInstruction();value->insertBefore(phi->getIncomingBlock(i)->getTerminator());expandConstants(*value);phi->setIncomingValue(i,value);}return;}
 for(unsigned i=0;i<instruction.getNumOperands();i++)if(auto *expr=dyn_cast<ConstantExpr>(instruction.getOperand(i))){auto *value=expr->getAsInstruction();value->insertBefore(&instruction);expandConstants(*value);instruction.setOperand(i,value);}
}
static void nativeAtomics(Module &m,Function &f,bool traced) {
 auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);unsigned sites=0;
 auto before=m.getOrInsertFunction("native_before_cas",FunctionType::get(Type::getVoidTy(c),{u64,u64,u64},false));
 auto after=m.getOrInsertFunction("native_after_cas",FunctionType::get(Type::getVoidTy(c),{u64,u64,u64,u64,u64},false));
 SmallVector<CallInst*,4> calls;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && isa<InlineAsm>(call->getCalledOperand()) && !call->getType()->isVoidTy())calls.push_back(call);
 for(auto *call:calls){auto *assembly=cast<InlineAsm>(call->getCalledOperand());bool pair=call->getType()->isStructTy();if(call->arg_size()!=4 || (!pair && !call->getType()->isIntegerTy(64)))report_fatal_error("Unexpected source exchange ABI");Value *expected=call->getArgOperand(pair?3:2),*desired=call->getArgOperand(1);
  if(traced){IRBuilder<> at(call);at.CreateCall(before,{at.CreatePtrToInt(call->getArgOperand(0),u64),expected,desired});IRBuilder<> end(call->getNextNode());Value *old=pair?end.CreateExtractValue(call,1):call;Value *success=pair?end.CreateZExt(end.CreateExtractValue(call,0),u64):end.CreateZExt(end.CreateICmpEQ(old,expected),u64);end.CreateCall(after,{end.CreatePtrToInt(call->getArgOperand(0),u64),expected,desired,old,success});}
  else {std::string label="data_tail_cas_site_"+std::to_string(sites);std::string body=".globl "+label+"\n"+label+":\n"+assembly->getAsmString();call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),body,assembly->getConstraintString(),assembly->hasSideEffects(),assembly->isAlignStack(),assembly->getDialect()));}
  sites++;
 }if(sites!=2)report_fatal_error("Expected two source exchange sites");outs()<<"native_cas_sites,"<<sites<<"\n";
 if(!traced){unsigned reloads=0;for(auto &bb:f)if(bb.getName()=="data_push_tail.bb.10")for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->isVolatile()){IRBuilder<> at(load);auto *type=FunctionType::get(at.getVoidTy(),false);at.CreateCall(InlineAsm::get(type,".globl data_tail_reload_site\ndata_tail_reload_site:","~{memory}",true));reloads++;}if(reloads!=1)report_fatal_error("Expected source failed-walk tail reload");}
}
static void bindAtomic(Module &m,Function &f) {
 auto *u64=Type::getInt64Ty(m.getContext());auto helper=m.getOrInsertFunction("probe_cas",FunctionType::get(u64,{u64,u64,u64},false));SmallVector<AtomicCmpXchgInst*,4> atomics;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AtomicCmpXchgInst>(&i))atomics.push_back(a);
 for(auto *a:atomics){if(a->getSuccessOrdering()!=AtomicOrdering::SequentiallyConsistent || a->getFailureOrdering()!=AtomicOrdering::SequentiallyConsistent || !a->getCompareOperand()->getType()->isIntegerTy(64))report_fatal_error("Unexpected existing 64-bit exchange lowering");IRBuilder<> at(a);auto *old=at.CreateCall(helper,{at.CreatePtrToInt(a->getPointerOperand(),u64),a->getCompareOperand(),a->getNewValOperand()});Value *pair=at.CreateInsertValue(PoisonValue::get(a->getType()),old,0);pair=at.CreateInsertValue(pair,at.CreateICmpEQ(old,a->getCompareOperand()),1);a->replaceAllUsesWith(pair);a->eraseFromParent();}if(atomics.size()!=2)report_fatal_error("Existing MC lowering must supply two cmpxchg sites");outs()<<"checked_private_cas_sites,"<<atomics.size()<<"\n";
}
static void relocate(Module &m,Function &f,bool native) {
 auto &c=m.getContext();auto *old=&f.getEntryBlock();auto *entry=BasicBlock::Create(c,"fixture.regions",&f,old);IRBuilder<> b(entry);auto *anchor=b.CreateBr(old);b.SetInsertPoint(anchor);
 auto region=m.getOrInsertFunction("native_region",FunctionType::get(b.getPtrTy(),{b.getInt64Ty()},false));
 SmallVector<AllocaInst*,4> scratch;for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))scratch.push_back(a);
 unsigned total=0;for(auto *a:scratch){auto *count=dyn_cast<ConstantInt>(a->getArraySize());if(!count)report_fatal_error("Dynamic private scratch");unsigned size=m.getDataLayout().getTypeAllocSize(a->getAllocatedType())*count->getZExtValue();if(size!=8)report_fatal_error("Expected scalarized descriptor state scratch");Value *pointer=native?static_cast<Value*>(b.CreateCall(region,{b.getInt64(SCRATCH_OFFSET+total)})):static_cast<Value*>(ConstantExpr::getIntToPtr(b.getInt64(ADDRESS_BASE+SCRATCH_OFFSET+total),b.getPtrTy()));outs()<<"scratch,"<<a->getName()<<","<<SCRATCH_OFFSET+total<<","<<size<<"\n";a->replaceAllUsesWith(pointer);a->eraseFromParent();total+=size;}
 if(total!=SCRATCH_BYTES)report_fatal_error("Unexpected scratch extent");outs()<<"scratch_total,"<<total<<"\n";
 SmallVector<Instruction*,128> instructions;for(auto &bb:f)for(auto &i:bb)instructions.push_back(&i);for(auto *i:instructions)expandConstants(*i);
}
static void splitAggregatePhis(Function &f) {
 SmallVector<PHINode*,8> phis;for(auto &bb:f)for(auto &i:bb)if(auto *phi=dyn_cast<PHINode>(&i);phi && phi->getType()->isStructTy())phis.push_back(phi);
 for(auto *phi:phis){auto *type=cast<StructType>(phi->getType());SmallVector<PHINode*,4> scalar;for(unsigned n=0;n<type->getNumElements();n++){auto *p=PHINode::Create(type->getElementType(n),phi->getNumIncomingValues(),phi->getName()+".field"+Twine(n),phi);scalar.push_back(p);for(unsigned j=0;j<phi->getNumIncomingValues();j++){IRBuilder<> b(phi->getIncomingBlock(j)->getTerminator());p->addIncoming(b.CreateExtractValue(phi->getIncomingValue(j),n),phi->getIncomingBlock(j));}}
  SmallVector<ExtractValueInst*,8> uses;for(auto *u:phi->users())if(auto *extract=dyn_cast<ExtractValueInst>(u);extract && extract->getNumIndices()==1)uses.push_back(extract);else report_fatal_error("Unexpected aggregate retry user");for(auto *extract:uses){extract->replaceAllUsesWith(scalar[extract->getIndices()[0]]);extract->eraseFromParent();}phi->eraseFromParent();
 }
 outs()<<"scalarized_aggregate_phis,"<<phis.size()<<"\n";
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
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> access;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))access.push_back(&i);
 for(auto *i:access) {
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=2 && width!=4 && width!=8)report_fatal_error("Unexpected global-lock access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy()),b.getInt64(load->isVolatile())});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else {auto *value=store->getValueOperand();b.CreateCall(writer,{address,b.getInt64(width),type->isPointerTy()?b.CreatePtrToInt(value,u64):b.CreateZExtOrTrunc(value,u64),b.getInt64(type->isPointerTy()),b.getInt64(store->isVolatile())});}
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("data_push_tail");
 if(!source || source->arg_size()!=2 || !source->getReturnType()->isIntegerTy(1))return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="probe_write" && f.getName()!="event" && f.getName()!="probe_edge" && f.getName()!="probe_zero" && f.getName()!="byte_read" && f.getName()!="byte_write" && f.getName()!="probe_cas" && f.getName()!="atomic_word" && f.getName()!="stage_word"){
  clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="fixture") {
  // Only this private fixture supplies these aligned array bases. This is not
  // a production alignment rule or an added caller guarantee for Linux.
  unsigned count=0;for(auto &f:*m)if(!f.isDeclaration())for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->getType()->isPointerTy()){load->setMetadata(LLVMContext::MD_align,MDNode::get(c,ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(c),8))));count++;}
  outs()<<"private_aligned_pointer_loads,"<<count<<"\n";
 }else if(mode=="source") {
  for(auto &bb:*source)for(auto &instruction:bb)if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction)){
   APInt offset(64,0);outs()<<"source_gep,";gep->print(outs());outs()<<"\n";
   if(gep->accumulateConstantOffset(m->getDataLayout(),offset))outs()<<"byte_offset,"<<offset.getSExtValue()<<"\n";
  }
  for(StringRef name:{"struct.printk_ringbuffer","struct.prb_desc_ring","struct.prb_data_ring","struct.prb_desc"})if(auto *record=StructType::getTypeByName(c,name)) {
   auto *layout=m->getDataLayout().getStructLayout(record);outs()<<"layout,"<<name<<","<<layout->getSizeInBytes()<<"\n";
   for(unsigned i=0;i<record->getNumElements();i++)outs()<<"field,"<<name<<","<<i<<","<<layout->getElementOffset(i)<<"\n";
  }
  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("data_tail_traced");inlineClosure(*traced);relocate(*m,*traced,true);nativeAtomics(*m,*traced,true);edges(*m,*traced,true);observe(*m,*traced,true);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  nativeAtomics(*m,*source,false);
  source->setName("data_tail_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;
  bindAtomic(*m,*source);inlineClosure(*source);relocate(*m,*source,false);splitAggregatePhis(*source);edges(*m,*source,false);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"data_tail_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<2;i++){auto *v=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i));map[source->getArg(i)]=i?v:b.CreateIntToPtr(v,b.getPtrTy());}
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
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(3),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(3),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && &body!=f && body.getName()!="probe_read" && body.getName()!="probe_write" && body.getName()!="event" && body.getName()!="probe_edge" && body.getName()!="probe_zero" && body.getName()!="byte_read" && body.getName()!="byte_write" && body.getName()!="probe_cas" && body.getName()!="atomic_word" && body.getName()!="stage_word")erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=q==16?group(*m,*f,16,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"data_tail_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
