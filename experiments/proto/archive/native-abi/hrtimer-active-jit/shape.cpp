// SPDX-License-Identifier: GPL-2.0-only
#define main unused_timer_main
#include "../../loops/hrtimer-compiled-steps/shape.cpp"
#undef main
#include "fixture.h"
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);
 for(auto *load:loads) {
  auto *type=load->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected timer read width");
  IRBuilder<> b(load);auto *value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(type->isPointerTy())});
  load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));load->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static void scalarDebug(Module &m,Function &f) {
 DIBuilder d(m);auto *file=d.createFile("hrtimer-active-jit", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"private timer entry",false,"",0);
 auto *u32=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);auto *pointer=d.createPointerType(nullptr,64);
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({u32,pointer})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 f.setSubprogram(sp);d.createParameterVariable(sp,"ctx",1,file,1,pointer,true);d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("hrtimer_active");if(!source || source->arg_size()!=1 || !source->getReturnType()->isIntegerTy(1))return 4;
 auto *timer=StructType::getTypeByName(c,"struct.hrtimer"),*base=StructType::getTypeByName(c,"struct.hrtimer_clock_base");if(!timer || !base)return 4;
 auto *tl=m->getDataLayout().getStructLayout(timer),*bl=m->getDataLayout().getStructLayout(base);
 if(tl->getSizeInBytes()!=80 || tl->getElementOffset(1)!=TIMER_BASE_OFFSET || tl->getElementOffset(2)!=TIMER_STATE_OFFSET || bl->getSizeInBytes()!=64 || bl->getElementOffset(3)!=BASE_SEQ_OFFSET || bl->getElementOffset(5)!=BASE_RUNNING_OFFSET)report_fatal_error("Configured timer layout changed");
 clearDebug(*source);source->setAttributes(AttributeList());unsigned label=0;for(auto &bb:*source)bb.setName((source->getName()+".bb."+Twine(label++)).str());
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("timer_traced");observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("timer_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"timer_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}
  unsigned cells=4;
  if(q)cells=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),3));at.CreateStore(at.getInt64(3),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),2));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(3),done);describe(*m,*f,4);
   outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n4,32,2,2,0,0\n";
  }
  f->setVisibility(GlobalValue::DefaultVisibility);source->dropAllReferences();source->eraseFromParent();auto *selected=q==16?group(*m,*f,16,cells):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"timer_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry);
  // Describe existing cut phases without changing its code or record encoding.
  for(auto &bb:*f)if(bb.getName().starts_with("pending"))for(auto &i:bb)if(auto *s=dyn_cast<StoreInst>(&i))if(auto *v=dyn_cast<ConstantInt>(s->getValueOperand()))outs()<<"pending_block,"<<bb.getName()<<","<<v->getZExtValue()<<"\n";
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
