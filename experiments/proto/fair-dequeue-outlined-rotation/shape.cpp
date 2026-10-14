// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/IR/DebugInfo.h"

static void inlineClosure(Function &root,Function *retain=nullptr) {
 unsigned calls=0;
 for (;;) {
  CallBase *selected=nullptr;
  for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && callee!=retain && !callee->isDeclaration())selected=call;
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
 SmallVector<Instruction*,128> access;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))access.push_back(&i);
 for(auto *i:access) {
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=4 && width!=8)report_fatal_error("Unexpected scheduler-tree access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else {auto *value=store->getValueOperand();b.CreateCall(writer,{address,b.getInt64(width),type->isPointerTy()?b.CreatePtrToInt(value,u64):b.CreateZExtOrTrunc(value,u64),b.getInt64(type->isPointerTy())});}
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Preserve the actual finite source body as a global call. The two integer
// arguments carry private fixture addresses, whose accesses go through the
// same bounded readers/writers used by the inlined control.
static Function *outlineRotation(Module &m,Function &root,Function &rotation){
 DominatorTree dom(rotation);LoopInfo loops(dom);if(!loops.empty() || rotation.arg_size()!=2 || !rotation.getReturnType()->isVoidTy())report_fatal_error("Rotation is not a finite two-argument source body");
 auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);
 auto *helper=Function::Create(FunctionType::get(Type::getVoidTy(c),{u64,u64},false),GlobalValue::ExternalLinkage,"rotation_complete",m);
 IRBuilder<> b(BasicBlock::Create(c,"capture",helper));ValueToValueMapTy map;
 for(unsigned i=0;i<2;i++)map[rotation.getArg(i)]=b.CreateIntToPtr(helper->getArg(i),b.getPtrTy());SmallVector<ReturnInst*,4> returns;CloneFunctionInto(helper,&rotation,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&rotation.getEntryBlock()]));clearDebug(*helper);observe(m,*helper,false);
 helper->setLinkage(GlobalValue::ExternalLinkage);helper->setVisibility(GlobalValue::DefaultVisibility);helper->setCallingConv(CallingConv::C);helper->setSection("");helper->addFnAttr(Attribute::NoInline);
 SmallVector<CallInst*,8> calls;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==&rotation)calls.push_back(call);
 if(calls.empty())report_fatal_error("No resolved rotation call remains");
 for(auto *call:calls){IRBuilder<> at(call);outs()<<"rotation_call,"<<call->getParent()->getName()<<"\n";at.CreateCall(helper,{at.CreatePtrToInt(call->getArgOperand(0),u64),at.CreatePtrToInt(call->getArgOperand(1),u64)});call->eraseFromParent();}
 DIBuilder d(m);auto *file=d.createFile("fair-dequeue-outlined-rotation", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"complete source rotation callback",false,"",0);auto *type=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *sp=d.createFunction(file,helper->getName(),helper->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({nullptr,type,type})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);helper->setSubprogram(sp);helper->getArg(0)->setName("old_node_address");helper->getArg(1)->setName("new_node_address");d.createParameterVariable(sp,"old_node_address",1,file,1,type,true);d.createParameterVariable(sp,"new_node_address",2,file,1,type,true);d.finalize();for(auto &bb:*helper)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
 outs()<<"outlined_rotation,source_blocks,"<<rotation.size()<<",call_sites,"<<calls.size()<<",parameters,i64_old;i64_new,result,void,source_loops,0\n";return helper;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("__dequeue_entity");if(!source || source->arg_size()!=2 || !source->getReturnType()->isVoidTy())return 4;
 auto *rotation=m->getFunction("min_vruntime_cb_rotate");if(!rotation || rotation->isDeclaration())report_fatal_error("Original rotation body absent");
 DebugInfoFinder debug;debug.processModule(*m);
 auto layout=[&](StringRef name,unsigned bytes,std::initializer_list<std::pair<StringRef,unsigned>> fields) {
  DICompositeType *found=nullptr;
  for(auto *type:debug.types())if(auto *record=dyn_cast<DICompositeType>(type);record && record->getName()==name && record->getSizeInBits()==bytes*8 && !record->getElements().empty())found=record;
  if(!found)report_fatal_error("Missing complete fixture layout");
  for(auto [field,offset]:fields){bool seen=false;for(auto *entry:found->getElements())if(auto *member=dyn_cast<DIDerivedType>(entry);member && member->getName()==field && member->getOffsetInBits()==offset*8)seen=true;if(!seen)report_fatal_error("Unexpected fixture field offset");}
  outs()<<"layout,"<<name<<","<<bytes<<"\n";
 };
 layout("sched_entity",256,{{"load",0},{"run_node",16},{"deadline",40},{"min_vruntime",48},{"min_slice",56},{"max_slice",64},{"vruntime",120},{"slice",144}});
 layout("cfs_rq",256,{{"sum_w_vruntime",32},{"sum_weight",40},{"zero_vruntime",48},{"sum_shift",56},{"tasks_timeline",64}});
 // Source layouts have been checked. Retain the linked fixture's compile
 // unit and helper metadata; dropping it would prevent libbpf relocation.
 // The source functions lose their debug attachments in the loop below.
 SmallVector<MDNode*,4> fixtureUnits;
 if(auto *units=m->getNamedMetadata("llvm.dbg.cu")){
  for(auto *entry:units->operands())if(auto *unit=dyn_cast<DICompileUnit>(entry);unit && unit->getFile()->getFilename().ends_with("reader.bpf.c"))fixtureUnits.push_back(unit);
  units->eraseFromParent();
 }
 for(auto *unit:fixtureUnits)m->getOrInsertNamedMetadata("llvm.dbg.cu")->addOperand(unit);
 for(auto &g:m->globals())if(g.getName()!="storage" && g.getName()!="fair_dequeue_license")g.eraseMetadata(LLVMContext::MD_dbg);

 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event" && f.getName()!="probe_write" && f.getName()!="kind"){
  clearDebug(f);f.removeFnAttr("fentry-call");unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native" || mode=="traced") {
  source->setName(mode=="native"?"fair_dequeue_native":"fair_dequeue_traced");
  if(mode=="traced"){inlineClosure(*source);observe(*m,*source,true);}
  source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto &f:*m)if(!f.isDeclaration() && &f!=source)f.setLinkage(GlobalValue::InternalLinkage);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;
  inlineClosure(*source,q==2?rotation:nullptr);if(q==2)outlineRotation(*m,*source,*rotation);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"fair_dequeue_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<2;i++) {
   auto *word=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i));
   map[source->getArg(i)]=b.CreateIntToPtr(word,b.getPtrTy());
  }
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *&ret:returns){IRBuilder<> at(ret);auto *replacement=at.CreateRet(at.getInt64(0));ret->eraseFromParent();ret=replacement;}
  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(ordinal));ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  DominatorTree sourceDom(*f);LoopInfo sourceLoops(sourceDom);for(auto *loop:sourceLoops.getLoopsInPreorder()){SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";}
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(7),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(7),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>512)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source || body.getName()=="__rb_erase_color" || body.getName()=="min_vruntime_cb_rotate"))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"fair_dequeue_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
