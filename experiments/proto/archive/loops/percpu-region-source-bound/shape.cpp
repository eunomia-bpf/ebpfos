// SPDX-License-Identifier: GPL-2.0-only
// Reuse descriptions only: this question leaves the source loop intact.
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main

static void observe(Module &m,Function &f,bool native,unsigned capacity,bool indexBound) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));
 SmallVector<Instruction*,32> accesses;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses) {
  auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);auto *type=l?l->getType():s->getValueOperand()->getType();
  unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if((width!=4 && width!=8) || (s && !type->isIntegerTy(32)))report_fatal_error("Unexpected source access");
  IRBuilder<> b(i);Value *address=b.CreatePtrToInt(l?l->getPointerOperand():s->getPointerOperand(),u64);
  if(l) {
   Value *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});
   if(!native && capacity && (l->getMetadata("proto.capacity") || (indexBound && l->getMetadata("proto.offset")))) {
    // Diagnostic producer facts, redundant for the tested legal inputs.
    // No Linux-wide cap or all-writer inference is claimed.
    unsigned maximum=l->getMetadata("proto.capacity")?capacity:capacity*1024;
    value=b.CreateZExt(b.CreateBinaryIntrinsic(Intrinsic::umin,b.CreateTrunc(value,b.getInt32Ty()),b.getInt32(maximum)),u64);
   }
   l->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));
  }else b.CreateCall(writer,{address,b.getInt64(width),b.CreateZExt(s->getValueOperand(),u64)});
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("pcpu_next_md_free_region");auto *chunk=StructType::getTypeByName(c,"struct.pcpu_chunk");
 if(!source || source->arg_size()!=3 || !source->getReturnType()->isVoidTy() || !chunk)return 4;
 const auto *layout=m->getDataLayout().getStructLayout(chunk);
 if(layout->getElementOffset(6)!=80 || layout->getElementOffset(12)!=108 || m->getDataLayout().getTypeAllocSize(chunk)!=128)report_fatal_error("Configured chunk layout changed");
 clearDebug(*source);source->removeFnAttr("fentry-call");
 for(auto &bb:*source)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)) {
  if(l->getPointerOperand()==source->getArg(1))l->setMetadata("proto.offset",MDNode::get(c,{}));
  if(auto *gep=dyn_cast<GetElementPtrInst>(l->getPointerOperand());gep && gep->getSourceElementType()==chunk && gep->getNumOperands()==3 && cast<ConstantInt>(gep->getOperand(2))->getZExtValue()==12)
   l->setMetadata("proto.capacity",MDNode::get(c,{}));
 }
 StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("region_traced");
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);observe(*m,*traced,true,0,false);
  source->setName("region_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  unsigned capacity=variant==100512?512:variant;bool indexBound=variant && variant!=100512;
  observe(*m,*source,false,capacity,indexBound);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"region_scan",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<3;i++)map[source->getArg(i)]=b.CreateIntToPtr(b.getInt64(0x100000000ULL+(i==1?128:i==2?132:0)),b.getPtrTy());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(at.getInt64(0),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));at.CreateRet(at.getInt64(1));ret->eraseFromParent();}
  auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"invalid.record",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"already.complete",f);
  b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);
  b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
  auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);
  describe(*m,*f,6);DominatorTree dom(*f);LoopInfo loops(dom);
  outs()<<"variant,capacity,index_bound,source_loops,remaining_loops,record_bytes\n"<<variant<<","<<capacity<<","<<indexBound<<",1,"<<loops.getLoopsInPreorder().size()<<",48\n";
  if(loops.getLoopsInPreorder().size()!=1)report_fatal_error("Source loop changed");source->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"region_entry",*m);entry->setSection("tc");
  b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(f,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
