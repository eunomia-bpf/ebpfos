// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"

static void helperDebug(Module &m,Function &f,bool reader) {
 DIBuilder d(m);auto *file=d.createFile("strcasecmp-verified-steps",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"read observations",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 SmallVector<Metadata*,4> types;types.push_back(reader?d.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char):nullptr);
 for(auto &a:f.args()){(void)a;types.push_back(u64);}
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
 f.setSubprogram(sp);unsigned n=0;for(auto &a:f.args()){a.setName("value"+Twine(n));d.createParameterVariable(sp,a.getName(),++n,file,1,u64,true);}d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void observe(Module &m,Function &f,bool native) {
 auto &c=m.getContext();SmallVector<LoadInst*,4> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))loads.push_back(l);
 if(loads.size()!=4)report_fatal_error("Expected two string and two classification reads");
 auto read=m.getOrInsertFunction(native?"trace_read_byte":"string_read_byte",FunctionType::get(Type::getInt8Ty(c),{Type::getInt64Ty(c),Type::getInt64Ty(c),Type::getInt64Ty(c)},false));
 auto trace=m.getOrInsertFunction("save_read_event",FunctionType::get(Type::getVoidTy(c),{Type::getInt64Ty(c)},false));
 unsigned strings=0,tables=0;auto *classification=m.getGlobalVariable("_ctype");
 for(auto *l:loads) {
  unsigned kind=getUnderlyingObject(l->getPointerOperand())==classification?2+tables++:strings++;
  if(kind>3)report_fatal_error("Unexpected read stream");
  IRBuilder<> b(l);Value *index;
  if(kind<2) {
   Value *base=native?static_cast<Value*>(f.getArg(kind)):b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),kind+1)),b.getPtrTy());
   index=b.CreateSub(b.CreatePtrToInt(l->getPointerOperand(),b.getInt64Ty()),b.CreatePtrToInt(base,b.getInt64Ty()));
  } else index=cast<GetElementPtrInst>(l->getPointerOperand())->getOperand(2);
  if(native || kind<2) {
   auto *value=b.CreateCall(read,{b.CreatePtrToInt(l->getPointerOperand(),b.getInt64Ty()),b.getInt64(kind),index});l->replaceAllUsesWith(value);l->eraseFromParent();
  } else {
   b.SetInsertPoint(l->getNextNode());auto *upper=b.CreateZExt(l,b.getInt64Ty());
   auto *token=b.CreateOr(b.CreateShl(index,10),b.CreateOr(b.CreateShl(upper,2),b.getInt64(kind)));b.CreateCall(trace,{token});
  }
 }
 if(strings!=2 || tables!=2)report_fatal_error("Expected two string streams and two table streams");
}
static void readers(Module &m,GlobalVariable &storage,unsigned slots) {
 auto *trace=m.getFunction("save_read_event");auto *read=m.getFunction("string_read_byte");auto &c=m.getContext();
 IRBuilder<> b(BasicBlock::Create(c,"entry",trace));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),&storage,n);};
 auto *count=b.CreateLoad(b.getInt64Ty(),field(slots+2049));auto *save=BasicBlock::Create(c,"save",trace),*bad=BasicBlock::Create(c,"overflow",trace),*done=BasicBlock::Create(c,"done",trace);
 b.CreateCondBr(b.CreateICmpULT(count,b.getInt64(64)),save,bad);b.SetInsertPoint(save);
 b.CreateStore(trace->getArg(0),b.CreateGEP(b.getInt64Ty(),field(slots+2050),count));b.CreateStore(b.CreateAdd(count,b.getInt64(1)),field(slots+2049));b.CreateBr(done);
 b.SetInsertPoint(bad);b.CreateStore(b.getInt64(1),field(slots+2048));b.CreateBr(done);b.SetInsertPoint(done);b.CreateRetVoid();trace->setLinkage(GlobalValue::InternalLinkage);trace->addFnAttr(Attribute::NoInline);helperDebug(m,*trace,false);
 b.SetInsertPoint(BasicBlock::Create(c,"read",read));auto *byte=b.CreateAlloca(b.getInt8Ty());b.CreateStore(b.getInt8(0),byte);
 auto *proto=FunctionType::get(b.getInt64Ty(),{b.getPtrTy(),b.getInt32Ty(),b.getPtrTy()},false);
 auto *rc=b.CreateCall(proto,ConstantExpr::getIntToPtr(b.getInt64(113),b.getPtrTy()),{byte,b.getInt32(1),b.CreateIntToPtr(read->getArg(0),b.getPtrTy())});
 auto *fault=BasicBlock::Create(c,"fault",read),*finish=BasicBlock::Create(c,"finish",read);b.CreateCondBr(b.CreateICmpNE(rc,b.getInt64(0)),fault,finish);b.SetInsertPoint(fault);b.CreateStore(b.getInt64(1),field(slots+2048));b.CreateBr(finish);b.SetInsertPoint(finish);
 auto *value=b.CreateLoad(b.getInt8Ty(),byte);auto *token=b.CreateOr(b.CreateShl(read->getArg(2),10),b.CreateOr(b.CreateShl(b.CreateZExt(value,b.getInt64Ty()),2),read->getArg(1)));b.CreateCall(trace,{token});b.CreateRet(value);read->setLinkage(GlobalValue::InternalLinkage);read->addFnAttr(Attribute::NoInline);helperDebug(m,*read,true);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("strcasecmp");auto *table=m->getGlobalVariable("_ctype");if(!source || source->arg_size()!=2 || !table || !table->hasInitializer())return 4;
 clearDebug(*source);StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("strcasecmp_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*traced);traced->setAttributes(AttributeList());traced->setMetadata("ebpfos.source.value-abi",nullptr);observe(*m,*traced,true);
  source->setName("strcasecmp_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,quantum?"strcasecmp_step":"strcasecmp_original",*m);
  auto *capture=BasicBlock::Create(c,"capture.arguments",step);IRBuilder<> args(capture);ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++)map[source->getArg(n)]=args.CreateIntToPtr(args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),n+1)),args.getPtrTy());
  SmallVector<ReturnInst*,8> returns;CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);args.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));step->setAttributes(AttributeList());step->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*step);observe(*m,*step,false);
  unsigned slots=6;if(quantum)slots=cut(*m,*step);else {
   auto *first=&step->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",step,first),*bad=BasicBlock::Create(c,"null.record",step);IRBuilder<> b(guard);b.CreateCondBr(b.CreateICmpEQ(step->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()),at.CreateConstGEP1_64(at.getInt64Ty(),step->getArg(0),5));ret->setOperand(0,at.getInt64(1));}step->setMetadata("ebpfos.source.value-abi",nullptr);describe(*m,*step,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  auto *array=ArrayType::get(Type::getInt64Ty(c),slots+2114);auto *storage=new GlobalVariable(*m,array,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(array),"strcasecmp_storage");readers(*m,*storage,slots);source->eraseFromParent();auto *selected=quantum>1?group(*m,*step,quantum,slots):step;
  auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"strcasecmp_entry",*m);entry->setSection("tc");IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto *record=b.CreateConstGEP1_64(b.getInt64Ty(),storage,0);
  for(unsigned n=0;n<2;n++)b.CreateStore(b.CreatePtrToInt(b.CreateConstGEP1_64(b.getInt64Ty(),storage,slots+n*1024),b.getInt64Ty()),b.CreateConstGEP1_64(b.getInt64Ty(),record,n+1));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{record}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  auto *license=ConstantDataArray::getString(c,"GPL",true);auto *lic=new GlobalVariable(*m,license->getType(),true,GlobalValue::ExternalLinkage,license,"strcasecmp_license");lic->setSection("license");
 } else return 9;
 if(verifyModule(*m,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 11;WriteBitcodeToFile(*m,out);
}
