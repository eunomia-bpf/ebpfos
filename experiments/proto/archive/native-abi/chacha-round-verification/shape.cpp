// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../../loops/integer-parser-verified-steps/shape.cpp"
#undef main
static void rotateDebug(Module &m,Function &f) {
 DIBuilder d(m);auto *file=d.createFile("chacha-round-verification", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"scalar rotate boundary",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *type=d.createSubroutineType(d.getOrCreateTypeArray({u64,u64}));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f.setSubprogram(sp);f.getArg(0)->setName("value");d.createParameterVariable(sp,"value",1,file,1,u64,true);d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void outline(Module &m,Function &root) {
 SmallVector<CallInst*,32> calls;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getIntrinsicID()==Intrinsic::fshl)calls.push_back(call);
 unsigned n=0;for(auto *call:calls){auto *amount=dyn_cast<ConstantInt>(call->getArgOperand(2));if(!amount || call->getArgOperand(0)!=call->getArgOperand(1) || !call->getType()->isIntegerTy(32))report_fatal_error("Not a constant i32 rotation");unsigned bits=amount->getZExtValue();auto name="rotate32_"+Twine(bits);auto *helper=m.getFunction(name.str());
  if(!helper){helper=Function::Create(FunctionType::get(Type::getInt64Ty(m.getContext()),{Type::getInt64Ty(m.getContext())},false),GlobalValue::ExternalLinkage,name,m);IRBuilder<> b(BasicBlock::Create(m.getContext(),"rotate",helper));auto *value=b.CreateTrunc(helper->getArg(0),b.getInt32Ty());auto *rotate=Intrinsic::getDeclaration(&m,Intrinsic::fshl,{b.getInt32Ty()});b.CreateRet(b.CreateZExt(b.CreateCall(rotate,{value,value,b.getInt32(bits)}),b.getInt64Ty()));helper->addFnAttr(Attribute::NoInline);rotateDebug(m,*helper);}
  IRBuilder<> b(call);auto *value=b.CreateTrunc(b.CreateCall(helper,{b.CreateZExt(call->getArgOperand(0),b.getInt64Ty())}),b.getInt32Ty());call->replaceAllUsesWith(value);call->eraseFromParent();n++;
 }
 outs()<<"outlined_rotations,"<<n<<"\n";
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 unsigned reads=0,writes=0;for(auto *i:accesses){auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);auto *type=l?l->getType():s->getValueOperand()->getType();if(!type->isIntegerTy(32))report_fatal_error("Unexpected source access");IRBuilder<> b(i);auto *address=b.CreatePtrToInt(l?l->getPointerOperand():s->getPointerOperand(),u64);
  if(l){l->replaceAllUsesWith(b.CreateTrunc(b.CreateCall(reader,{address,b.getInt64(4),b.getInt64(0)}),type));reads++;}else{b.CreateCall(writer,{address,b.getInt64(4),b.CreateZExt(s->getValueOperand(),u64),b.getInt64(0)});writes++;}i->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);outs()<<"source_reads,"<<reads<<"\nsource_writes,"<<writes<<"\n";
}
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("chacha_permute");if(!source || source->arg_size()!=2 || !source->getReturnType()->isVoidTy())return 4;
 clearDebug(*source);source->removeFnAttr("fentry-call");unsigned number=0;for(auto &bb:*source)bb.setName("source.bb."+Twine(number++));StringRef mode(argv[2]);unsigned q,outlined;if(StringRef(argv[3]).getAsInteger(10,q)||StringRef(argv[4]).getAsInteger(10,outlined)||outlined>1)return 5;
 if(mode=="native" || mode=="traced" || mode=="native-outlined") {
  source->setName(mode=="native"?"chacha_native":mode=="traced"?"chacha_traced":"chacha_outlined");if(mode=="native-outlined")outline(*m,*source);if(mode=="traced")observe(*m,*source,true);
  source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto &f:*m)if(!f.isDeclaration() && &f!=source)f.setLinkage(GlobalValue::InternalLinkage);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;if(outlined)outline(*m,*source);else outs()<<"outlined_rotations,0\n";observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"chacha_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),0)),b.getPtrTy());map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *&ret:returns){IRBuilder<> at(ret);auto *replacement=at.CreateRet(at.getInt64(0));ret->eraseFromParent();ret=replacement;}
  unsigned slots=6;if(q)slots=cut(*m,*f);else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(at.getInt64(0),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>128)report_fatal_error("Diagnostic frame too small");source->dropAllReferences();source->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"chacha_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
