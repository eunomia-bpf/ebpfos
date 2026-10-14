// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/Analysis/ValueTracking.h"

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);
 for(auto *load:loads) {
  auto *type=load->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected length read");
  IRBuilder<> b(load);auto *value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(type->isPointerTy())});
  load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));load->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Copy a side-effect-free header exit test onto the back edge. The
// continuing arm still reaches the original header; only its empty exit
// bypasses a pending return. This is not a new bound on the source count.
static void moveEmptyExitBeforeCut(Function &f) {
 outs()<<"EXIT_TEST_BEFORE_BEGIN\n";f.print(outs());outs()<<"EXIT_TEST_BEFORE_END\n";
 DominatorTree dom(f);LoopInfo loops(dom);if(loops.getLoopsInPreorder().size()!=1)report_fatal_error("Expected one selected source loop");auto *loop=loops.getLoopsInPreorder()[0];auto *header=loop->getHeader();auto *latch=loop->getLoopLatch();auto *branch=dyn_cast<BranchInst>(header->getTerminator());
 if(!latch || !branch || !branch->isConditional())report_fatal_error("No conditional header exit");
 unsigned outside=loop->contains(branch->getSuccessor(0))?1:0;auto *exit=branch->getSuccessor(outside);
 if(loop->contains(exit) || !loop->contains(branch->getSuccessor(1-outside)))report_fatal_error("Expected one header exit");
 for(auto &i:*header)if(!isa<PHINode>(i) && !i.isTerminator())if(i.mayReadOrWriteMemory() || !isSafeToSpeculativelyExecute(&i))report_fatal_error("Header test has effects or unsafe operations");
 // Exit values used by the copied path must have explicit predecessor PHIs.
 for(auto &i:*header)for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && !loop->contains(use->getParent()) && (!isa<PHINode>(use) || use->getParent()!=exit))report_fatal_error("Header exit value is not represented by an exit PHI");
 auto *copy=BasicBlock::Create(f.getContext(),"source.count.exit",&f);ValueToValueMapTy map;
 for(auto &phi:header->phis()){int incoming=phi.getBasicBlockIndex(latch);if(incoming<0)report_fatal_error("Missing back-edge PHI input");map[&phi]=phi.getIncomingValue(incoming);}
 for(auto &i:*header)if(!isa<PHINode>(i) && !i.isTerminator()){auto *clone=i.clone();clone->insertInto(copy,copy->end());map[&i]=clone;}
 for(auto &i:*copy)RemapInstruction(&i,map,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);
 auto *condition=MapValue(branch->getCondition(),map,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);auto *next0=outside==0?exit:header;auto *next1=outside==1?exit:header;BranchInst::Create(next0,next1,condition,copy);
 for(auto &phi:exit->phis()){int incoming=phi.getBasicBlockIndex(header);if(incoming<0)report_fatal_error("Missing source header exit PHI input");phi.addIncoming(MapValue(phi.getIncomingValue(incoming),map,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals),copy);}
 for(auto &phi:header->phis())phi.setIncomingBlock(phi.getBasicBlockIndex(latch),copy);
 auto *term=latch->getTerminator();unsigned redirected=0;for(unsigned i=0;i<term->getNumSuccessors();i++)if(term->getSuccessor(i)==header){term->setSuccessor(i,copy);redirected++;}if(redirected!=1)report_fatal_error("Ambiguous selected back edge");
 SmallVector<Instruction*,8> dead;for(auto &i:*copy)if(isInstructionTriviallyDead(&i))dead.push_back(&i);for(auto *i:dead)RecursivelyDeleteTriviallyDeadInstructions(i);
 if(verifyFunction(f,&errs()))report_fatal_error("Invalid copied header exit");
 outs()<<"copied_header_exit,"<<header->getName()<<","<<latch->getName()<<","<<copy->getName()<<","<<exit->getName()<<"\nEXIT_TEST_AFTER_BEGIN\n";f.print(outs());outs()<<"EXIT_TEST_AFTER_END\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("strnchr");
 if(!source || source->arg_size()!=3 || !source->getReturnType()->isPointerTy())return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event"){
  clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("search_traced");observe(*m,*traced,true);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("search_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;
  observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"search_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1));
  map[source->getArg(2)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2)),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  returns.clear();for(auto &bb:*f)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  if(q==2)moveEmptyExitBeforeCut(*f);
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
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>128)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"search_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
