// SPDX-License-Identifier: GPL-2.0-only
// Reuse the generic LLVM backedge cut, not the parser-specific entry adapter.
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main

int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("strcmp");if(!source || source->arg_size()!=2)return 4;
 clearDebug(*source);StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 if(mode=="native") {
  source->setName("strcmp_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,quantum?"strcmp_step":"strcmp_original",*m);
  auto *capture=BasicBlock::Create(c,"capture.arguments",step);IRBuilder<> args(capture);ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++)map[source->getArg(n)]=args.CreateIntToPtr(args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),n+1)),args.getPtrTy());
  SmallVector<ReturnInst*,8> returns;CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);args.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));step->setAttributes(AttributeList());clearDebug(*step);
  unsigned slots=6;
  if(quantum)slots=cut(*m,*step);
  else {
   auto *first=&step->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",step,first);IRBuilder<> b(guard);auto *bad=BasicBlock::Create(c,"null.record",step);
   b.CreateCondBr(b.CreateICmpEQ(step->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()),at.CreateConstGEP1_64(at.getInt64Ty(),step->getArg(0),5));ret->setOperand(0,at.getInt64(1));}
   step->setMetadata("ebpfos.source.value-abi",nullptr);step->removeFnAttr(Attribute::Memory);describe(*m,*step,slots);
   outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  // Two 8192-byte input areas, followed by the diagnostic fault count.
  auto *array=ArrayType::get(Type::getInt64Ty(c),slots+2048+1);
  auto *storage=new GlobalVariable(*m,array,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(array),"strcmp_storage");
  lowerReads(*m,*step,*storage,slots+1536);
  auto *selected=quantum>1?group(*m,*step,quantum,slots):step;
  source->eraseFromParent();
  auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"strcmp_entry",*m);entry->setSection("tc");
  auto *start=BasicBlock::Create(c,"entry",entry);IRBuilder<> b(start);auto *record=b.CreateConstGEP1_64(b.getInt64Ty(),storage,0);
  for(unsigned n=0;n<2;n++) {
   auto *input=b.CreateConstGEP1_64(b.getInt64Ty(),storage,slots+n*1024);
   b.CreateStore(b.CreatePtrToInt(input,b.getInt64Ty()),b.CreateConstGEP1_64(b.getInt64Ty(),record,n+1));
  }
  b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{record}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  auto *license=ConstantDataArray::getString(c,"GPL",true);auto *lic=new GlobalVariable(*m,license->getType(),true,GlobalValue::ExternalLinkage,license,"strcmp_license");lic->setSection("license");
 } else return 9;
 if(verifyModule(*m,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 11;WriteBitcodeToFile(*m,out);
}
