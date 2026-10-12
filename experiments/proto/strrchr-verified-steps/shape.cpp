// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main

static void observe(Module &m,Function &f,bool native) {
 SmallVector<LoadInst*,2> reads;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))reads.push_back(l);
 if(reads.size()!=1)report_fatal_error("Expected the source byte-read site");auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);
 auto reader=m.getOrInsertFunction(native?"trace_read_byte":"string_read_byte",FunctionType::get(Type::getInt8Ty(c),{u64,u64},false));
 auto *l=reads[0];IRBuilder<> b(l);auto *address=b.CreatePtrToInt(l->getPointerOperand(),u64);
 Value *base=native?b.CreatePtrToInt(f.getArg(0),u64):b.CreateLoad(u64,b.CreateConstGEP1_64(u64,f.getArg(0),1));
 auto *value=b.CreateCall(reader,{address,b.CreateSub(address,base)});l->replaceAllUsesWith(value);l->eraseFromParent();
}
static void reader(Module &m,GlobalVariable &storage,unsigned slots) {
 auto *f=m.getFunction("string_read_byte");auto &c=m.getContext();IRBuilder<> b(BasicBlock::Create(c,"read",f));
 auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),&storage,n);};
 auto *byte=b.CreateAlloca(b.getInt8Ty());b.CreateStore(b.getInt8(0),byte);
 auto *proto=FunctionType::get(b.getInt64Ty(),{b.getPtrTy(),b.getInt32Ty(),b.getPtrTy()},false);
 auto *rc=b.CreateCall(proto,ConstantExpr::getIntToPtr(b.getInt64(113),b.getPtrTy()),{byte,b.getInt32(1),b.CreateIntToPtr(f->getArg(0),b.getPtrTy())});
 auto *fault=BasicBlock::Create(c,"fault",f),*trace=BasicBlock::Create(c,"trace",f),*save=BasicBlock::Create(c,"save",f),*overflow=BasicBlock::Create(c,"overflow",f),*done=BasicBlock::Create(c,"done",f);
 b.CreateCondBr(b.CreateICmpNE(rc,b.getInt64(0)),fault,trace);b.SetInsertPoint(fault);b.CreateStore(b.getInt64(1),field(slots+1024));b.CreateBr(trace);b.SetInsertPoint(trace);
 auto *value=b.CreateLoad(b.getInt8Ty(),byte);auto *count=b.CreateLoad(b.getInt64Ty(),field(slots+1025));b.CreateCondBr(b.CreateICmpULT(count,b.getInt64(64)),save,overflow);b.SetInsertPoint(save);
 auto *token=b.CreateOr(b.CreateShl(f->getArg(1),8),b.CreateZExt(value,b.getInt64Ty()));b.CreateStore(token,b.CreateGEP(b.getInt64Ty(),field(slots+1026),count));b.CreateStore(b.CreateAdd(count,b.getInt64(1)),field(slots+1025));b.CreateBr(done);
 b.SetInsertPoint(overflow);b.CreateStore(b.getInt64(1),field(slots+1024));b.CreateBr(done);b.SetInsertPoint(done);b.CreateRet(value);f->setLinkage(GlobalValue::InternalLinkage);f->addFnAttr(Attribute::NoInline);
 DIBuilder d(m);auto *file=d.createFile("strrchr-verified-steps",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"byte-read observations",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned),*u8=d.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
 auto *sp=d.createFunction(file,f->getName(),f->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({u8,u64,u64})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);f->setSubprogram(sp);
 f->getArg(0)->setName("address");f->getArg(1)->setName("offset");d.createParameterVariable(sp,"address",1,file,1,u64,true);d.createParameterVariable(sp,"offset",2,file,1,u64,true);d.finalize();for(auto &bb:*f)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("strrchr");if(!source || source->arg_size()!=2 || !source->getReturnType()->isPointerTy())return 4;
 clearDebug(*source);StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("strrchr_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*traced);traced->setAttributes(AttributeList());traced->setMetadata("ebpfos.source.value-abi",nullptr);observe(*m,*traced,true);
  source->setName("strrchr_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"strrchr_step":"strrchr_original",*m);
  auto *capture=BasicBlock::Create(c,"capture",f);IRBuilder<> b(capture);ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2)),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setVisibility(GlobalValue::DefaultVisibility);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}observe(*m,*f,false);
  unsigned slots=6;if(q)slots=cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto *ret:returns){IRBuilder<> out(ret);out.CreateStore(ret->getReturnValue(),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,out.getInt64(1));}f->setMetadata("ebpfos.source.value-abi",nullptr);describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  auto *array=ArrayType::get(Type::getInt64Ty(c),slots+1090);auto *storage=new GlobalVariable(*m,array,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(array),"strrchr_storage");reader(*m,*storage,slots);source->eraseFromParent();auto *selected=q>1?group(*m,*f,q,slots):f;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"strrchr_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));auto *record=b.CreateConstGEP1_64(b.getInt64Ty(),storage,0);
  b.CreateStore(b.CreatePtrToInt(b.CreateConstGEP1_64(b.getInt64Ty(),storage,slots),b.getInt64Ty()),b.CreateConstGEP1_64(b.getInt64Ty(),record,1));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{record}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  auto *license=ConstantDataArray::getString(c,"GPL",true);auto *lic=new GlobalVariable(*m,license->getType(),true,GlobalValue::ExternalLinkage,license,"strrchr_license");lic->setSection("license");
 } else return 9;
 if(verifyModule(*m,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 11;WriteBitcodeToFile(*m,out);return 0;
}
