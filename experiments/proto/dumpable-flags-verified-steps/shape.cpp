// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
static void accesses(Module &m,Function &f) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto read=m.getOrInsertFunction("probe_read",FunctionType::get(u64,{u64},false));
 auto cas=m.getOrInsertFunction("probe_cas",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<Instruction*,4> sites;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<AtomicCmpXchgInst>(i))sites.push_back(&i);
 unsigned reads=0,atomics=0;
 for(auto *i:sites) {
  IRBuilder<> b(i);
  if(auto *load=dyn_cast<LoadInst>(i)) {
   if(!load->getType()->isIntegerTy(64) || !load->isVolatile())report_fatal_error("Unexpected source load");
   load->replaceAllUsesWith(b.CreateCall(read,{b.CreatePtrToInt(load->getPointerOperand(),u64)}));reads++;
  }else {
   auto *cx=cast<AtomicCmpXchgInst>(i);
   if(!cx->getCompareOperand()->getType()->isIntegerTy(64) || cx->isWeak() || cx->getSuccessOrdering()!=AtomicOrdering::SequentiallyConsistent || cx->getFailureOrdering()!=AtomicOrdering::SequentiallyConsistent)report_fatal_error("Unexpected source compare exchange");
   auto *old=b.CreateCall(cas,{b.CreatePtrToInt(cx->getPointerOperand(),u64),cx->getCompareOperand(),cx->getNewValOperand()});
   Value *pair=b.CreateInsertValue(PoisonValue::get(cx->getType()),old,0);
   pair=b.CreateInsertValue(pair,b.CreateICmpEQ(old,cx->getCompareOperand()),1);cx->replaceAllUsesWith(pair);atomics++;
  }
  i->eraseFromParent();
 }
 if(reads!=1 || atomics!=2)report_fatal_error("Unexpected source primitive count");
 outs()<<"source_reads,"<<reads<<"\nsource_atomic_sites,"<<atomics<<"\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("set_dumpable");if(!source || source->arg_size()!=2 || !source->getReturnType()->isVoidTy())return 4;
 unsigned offset=0;bool found=false;
 for(auto &bb:*source)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->getType()->isIntegerTy(64)) {
  auto *gep=dyn_cast<GetElementPtrInst>(load->getPointerOperand());APInt displacement(64,0);
  if(!gep || gep->getPointerOperand()!=source->getArg(0) || !gep->accumulateConstantOffset(m->getDataLayout(),displacement))report_fatal_error("Unknown flags address");
  offset=displacement.getZExtValue();found=true;
 }
 if(!found || offset%8 || offset+8>8192)return 4;
 outs()<<"flags_offset,"<<offset<<"\n";clearDebug(*source);source->removeFnAttr("fentry-call");
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {source->setName("dumpable_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);}
 else if(mode=="bpf") {
  accesses(*m,*source);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"dumpable_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.getInt64(0x100000000ULL),b.getPtrTy());
  map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *ret:returns){IRBuilder<> at(ret);at.CreateRet(at.getInt64(0));ret->eraseFromParent();}
  DominatorTree dom(*f);LoopInfo loops(dom);unsigned aggregatePhis=0;
  for(auto &bb:*f)for(auto &i:bb)if(isa<PHINode>(i) && i.getType()->isAggregateType())aggregatePhis++;
  outs()<<"source_loops,"<<loops.getLoopsInPreorder().size()<<"\naggregate_phis,"<<aggregatePhis<<"\n";outs().flush();
  if(q)cut(*m,*f); // Keep the generic cut unchanged, including its refusal.
  else {
   for(auto &bb:*f)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator())){IRBuilder<> at(ret);at.CreateStore(at.getInt64(0),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));
   describe(*m,*f,6);
  }
  source->eraseFromParent();f->setVisibility(GlobalValue::DefaultVisibility);
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"dumpable_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(f,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
