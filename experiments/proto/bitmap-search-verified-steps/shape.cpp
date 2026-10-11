// SPDX-License-Identifier: GPL-2.0-only
// The backedge cut is shared with the parser and string prototypes.
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main

static void wordReader(Module &m,Function &root,GlobalVariable &storage,unsigned slots) {
 auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);
 auto *reader=Function::Create(FunctionType::get(u64,{u64},false),GlobalValue::InternalLinkage,"bitmap_read_word",m);
 auto *entry=BasicBlock::Create(c,"read",reader);IRBuilder<> b(entry);
 auto *word=b.CreateAlloca(u64);b.CreateStore(b.getInt64(0),word);
 auto field=[&](unsigned n){return b.CreateConstGEP1_64(u64,&storage,n);};
 auto *count=b.CreateLoad(u64,field(slots+1025));
 b.CreateStore(b.CreateAdd(count,b.getInt64(1)),field(slots+1025));
 auto *save=BasicBlock::Create(c,"trace",reader),*load=BasicBlock::Create(c,"load",reader);
 b.CreateCondBr(b.CreateICmpULT(count,b.getInt64(1024)),save,load);
 b.SetInsertPoint(save);
 // Both addresses in the diagnostic trace are encoded scalar values. A
 // ptrtoint of the global object would retain a verifier map-pointer type.
 auto *base=b.CreateLoad(u64,field(0));
 b.CreateStore(b.CreateLShr(b.CreateSub(reader->getArg(0),base),b.getInt64(3)),b.CreateGEP(u64,field(slots+1026),count));b.CreateBr(load);
 b.SetInsertPoint(load);
 auto *prototype=FunctionType::get(u64,{b.getPtrTy(),b.getInt32Ty(),b.getPtrTy()},false);
 auto *status=b.CreateCall(prototype,ConstantExpr::getIntToPtr(b.getInt64(113),b.getPtrTy()),{word,b.getInt32(8),b.CreateIntToPtr(reader->getArg(0),b.getPtrTy())});
 auto *bad=BasicBlock::Create(c,"read.error",reader),*done=BasicBlock::Create(c,"done",reader);
 b.CreateCondBr(b.CreateICmpNE(status,b.getInt64(0)),bad,done);b.SetInsertPoint(bad);
 b.CreateAtomicRMW(AtomicRMWInst::Add,field(slots+1024),b.getInt64(1),MaybeAlign(8),AtomicOrdering::SequentiallyConsistent);b.CreateBr(done);
 b.SetInsertPoint(done);b.CreateRet(b.CreateLoad(u64,word));reader->addFnAttr(Attribute::NoInline);
 DIBuilder d(m);auto *file=d.createFile("bitmap-search-verified-steps",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"word-read diagnostic",false,"",0);
 auto *type=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto *sp=d.createFunction(file,reader->getName(),reader->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({type,type})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
 reader->setSubprogram(sp);reader->getArg(0)->setName("address");d.createParameterVariable(sp,"address",1,file,1,type,true);d.finalize();
 for(auto &bb:*reader)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
 auto *old=m.getFunction("__ebpfos_read_64_a8");if(!old)report_fatal_error("Saved word-read lowering missing");
 SmallVector<CallInst*,4> calls;
 for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==old)calls.push_back(call);
 if(calls.size()!=2)report_fatal_error("Expected the two original word-read sites");
 for(auto *call:calls){IRBuilder<> at(call);auto *value=at.CreateCall(reader,{at.CreatePtrToInt(call->getArgOperand(0),u64)});call->replaceAllUsesWith(value);call->eraseFromParent();}
 if(!old->use_empty())report_fatal_error("Unexpected remaining word reader use");old->eraseFromParent();
}

int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("_find_next_bit");if(!source || source->arg_size()!=3)return 4;
 clearDebug(*source);StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 if(mode=="native") {
  // Native source has the original pointer/count/start interface and TZCNT.
  if(!source->getArg(0)->getType()->isPointerTy())return 6;
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);
  traced->setName("find_next_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*traced);
  auto reader=m->getOrInsertFunction("trace_read_word",FunctionType::get(Type::getInt64Ty(c),{Type::getInt64Ty(c)},false));
  SmallVector<LoadInst*,4> reads;for(auto &bb:*traced)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->getType()->isIntegerTy(64))reads.push_back(load);
  if(reads.size()!=2)return 7;
  for(auto *load:reads){IRBuilder<> b(load);auto *word=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),b.getInt64Ty())});load->replaceAllUsesWith(word);load->eraseFromParent();}
  // The trace has observable effects, so retain neither source readonly facts
  // nor the source numeric/address ABI metadata on this diagnostic clone.
  traced->setAttributes(AttributeList());traced->setMetadata("ebpfos.source.value-abi",nullptr);
  source->setName("find_next_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  // Saved compiler lowering: count, start, pointer to encoded source address.
  if(!source->getArg(2)->getType()->isPointerTy())return 6;
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,quantum?"bitmap_search_step":"bitmap_search_original",*m);
  auto *capture=BasicBlock::Create(c,"capture.arguments",step);IRBuilder<> args(capture);ValueToValueMapTy map;
  map[source->getArg(0)]=args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),2));
  map[source->getArg(1)]=args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),3));
  // The encoded-address tail starts at the record base. Passing the verified
  // record argument itself keeps its type across every resume entry; creating
  // an interior pointer and carrying it as an integer would lose that type.
  map[source->getArg(2)]=step->getArg(0);
  SmallVector<ReturnInst*,8> returns;CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);args.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));step->setAttributes(AttributeList());clearDebug(*step);
  unsigned slots=6;
  if(quantum)slots=cut(*m,*step);
  else {
   auto *first=&step->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",step,first);IRBuilder<> b(guard);auto *bad=BasicBlock::Create(c,"null.record",step);
   b.CreateCondBr(b.CreateICmpEQ(step->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),step->getArg(0),5));ret->setOperand(0,at.getInt64(1));}
   step->setMetadata("ebpfos.source.value-abi",nullptr);step->removeFnAttr(Attribute::Memory);describe(*m,*step,slots);
   outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  // Record; 1024 input words; fault/read counts; 1024 traced word indices.
  auto *array=ArrayType::get(Type::getInt64Ty(c),slots+2050);
  auto *storage=new GlobalVariable(*m,array,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(array),"bitmap_search_storage");
  source->eraseFromParent();wordReader(*m,*step,*storage,slots);auto *selected=quantum>1?group(*m,*step,quantum,slots):step;
  auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"bitmap_search_entry",*m);entry->setSection("tc");
  auto *start=BasicBlock::Create(c,"entry",entry);IRBuilder<> b(start);auto *record=b.CreateConstGEP1_64(b.getInt64Ty(),storage,0);auto *input=b.CreateConstGEP1_64(b.getInt64Ty(),storage,slots);
  b.CreateStore(b.CreatePtrToInt(input,b.getInt64Ty()),record);
  b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{record}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  auto *license=ConstantDataArray::getString(c,"GPL",true);auto *lic=new GlobalVariable(*m,license->getType(),true,GlobalValue::ExternalLinkage,license,"bitmap_search_license");lic->setSection("license");
 } else return 9;
 if(verifyModule(*m,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 11;WriteBitcodeToFile(*m,out);
}
