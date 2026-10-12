// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/Operator.h"
#include "compact.h"
#include "sharing.h"
#include "normalization.h"
#include "packing.h"
// Record the source argument behind each byte load, including cyclic cursors.
static void roots(Value *v,SmallPtrSetImpl<Value*> &seen,SmallPtrSetImpl<Argument*> &args) {
 if(!seen.insert(v).second)return;
 if(auto *a=dyn_cast<Argument>(v)){args.insert(a);return;}
 if(auto *g=dyn_cast<GEPOperator>(v)){roots(g->getPointerOperand(),seen,args);return;}
 if(auto *phi=dyn_cast<PHINode>(v)){for(auto &incoming:phi->incoming_values())roots(incoming,seen,args);return;}
 if(auto *cast=dyn_cast<CastInst>(v)){roots(cast->getOperand(0),seen,args);return;}
 report_fatal_error("Unknown byte-load origin");
}
static void tagLoads(Function &f) {
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)) {
  if(!l->getType()->isIntegerTy(8))report_fatal_error("Unexpected source load width");
  SmallPtrSet<Value*,16> seen;SmallPtrSet<Argument*,2> args;roots(l->getPointerOperand(),seen,args);
  if(args.size()!=1)report_fatal_error("Ambiguous byte-load origin");auto role=(*args.begin())->getArgNo();
  l->setMetadata("proto.strpbrk.role",MDNode::get(f.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(f.getContext()),role))));
 }
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64},false));SmallVector<LoadInst*,8> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))loads.push_back(l);
 if(loads.size()!=4)report_fatal_error("Unexpected source byte sites");
 for(auto *l:loads){auto *tag=l->getMetadata("proto.strpbrk.role");if(!tag)report_fatal_error("Lost byte-load origin");auto role=cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue();IRBuilder<> b(l);auto *value=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(role)}),b.getInt8Ty());l->replaceAllUsesWith(value);l->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static void localContextDebug(Module &m,Function &f) {
 clearDebug(f);DIBuilder d(m);auto *file=d.createFile("bounded-handoffs", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM bounded entry",false,"",0);
 auto *result=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);auto *argument=d.createPointerType(nullptr,64);
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({result,argument})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
 f.setSubprogram(sp);f.getArg(0)->setName("ctx");d.createParameterVariable(sp,"ctx",1,file,1,argument,true);d.finalize();for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static Function *removeUnusedContext(Module &m,Function &old) {
 if(old.arg_size()!=1 || !old.getArg(0)->use_empty())report_fatal_error("Context argument is used");
 auto name=old.getName().str();old.setName(name+".with_context");auto *f=Function::Create(FunctionType::get(old.getReturnType(),false),GlobalValue::ExternalLinkage,name,m);f->addFnAttr(Attribute::NoInline);
 ValueToValueMapTy map;map[old.getArg(0)]=PoisonValue::get(old.getArg(0)->getType());SmallVector<ReturnInst*,8> returns;CloneFunctionInto(f,&old,map,CloneFunctionChangeType::LocalChangesOnly,returns);old.eraseFromParent();clearDebug(*f);
 DIBuilder d(m);auto *file=d.createFile("global-handoff", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM unused argument removal",false,"",0);auto *result=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 auto *sp=d.createFunction(file,f->getName(),f->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({result})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f->setSubprogram(sp);d.finalize();for(auto &bb:*f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
 return f;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}auto *source=m->getFunction("strpbrk");if(!source || source->arg_size()!=2 || !source->getReturnType()->isPointerTy())return 4;
 tagLoads(*source);clearDebug(*source);source->removeFnAttr("fentry-call");StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;bool dynamic=variant==1000;unsigned repeats=dynamic?128:variant>=800?variant-800:0;unsigned q=1;bool compact=variant>=100;
 if(mode=="native") {
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("strpbrk_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*clone);observe(*m,*clone,true);
  source->setName("strpbrk_native");source->setVisibility(GlobalValue::DefaultVisibility);source->setLinkage(GlobalValue::ExternalLinkage);
 }else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"strpbrk_step":"strpbrk_original",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++)map[source->getArg(n)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),n+1)),b.getPtrTy());SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}clearDebug(*f);observe(*m,*f,false);unsigned slots=6;RecordLayout layout;
  if(q){slots=cut(*m,*f);if(compact)slots=compactSpills(*m,*f,slots);if(variant>=200)slots=shareSpills(*m,*f,slots,false,true);auto widths=removeNormalization(*f,true);layout=packSpills(*m,*f,widths,variant>=600);slots=layout.bytes/8;}else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto &bb:*f)if(&bb!=bad)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator())){IRBuilder<> r(ret);r.CreateStore(ret->getReturnValue(),r.CreateConstGEP1_64(r.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,r.getInt64(1));}describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,2,2,0,0\n";
  }
  if(slots>128)report_fatal_error("Fixture record too small");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);f->setSection("");source->eraseFromParent();auto *selected=q>1?group(*m,*f,q,slots):f;if(q>1)describeLayout(*m,*selected,layout);
  auto *storage=m->getGlobalVariable("storage");auto *mapA=m->getGlobalVariable("record_a"),*mapB=m->getGlobalVariable("record_b");if(!storage || !mapA || !mapB)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"strpbrk_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};
  auto *key=b.CreateAlloca(b.getInt32Ty());b.CreateStore(b.getInt32(0),key);
  auto *aBlock=BasicBlock::Create(c,"record.a",entry),*bBlock=BasicBlock::Create(c,"record.b",entry),*join=BasicBlock::Create(c,"record.join",entry);
  b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(2179)),b.getInt64(0)),aBlock,bBlock);
  auto *lookupType=FunctionType::get(b.getPtrTy(),{b.getPtrTy(),b.getPtrTy()},false);
  auto lookup=[&](BasicBlock *block,Value *map){b.SetInsertPoint(block);auto *record=b.CreateCall(lookupType,ConstantExpr::getIntToPtr(b.getInt64(1),b.getPtrTy()),{map,key});b.CreateBr(join);return record;};
  auto *recordA=lookup(aBlock,mapA),*recordB=lookup(bBlock,mapB);b.SetInsertPoint(join);auto *record=b.CreatePHI(b.getPtrTy(),2);record->addIncoming(recordA,aBlock);record->addIncoming(recordB,bBlock);
  auto *bad=BasicBlock::Create(c,"missing.record",entry),*ready=BasicBlock::Create(c,"record.ready",entry);b.CreateCondBr(b.CreateICmpEQ(record,ConstantPointerNull::get(b.getPtrTy())),bad,ready);b.SetInsertPoint(bad);b.CreateRet(b.getInt32(3));b.SetInsertPoint(ready);
  auto recordField=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),record,n);};
  auto *input=b.CreatePtrToInt(field(128),b.getInt64Ty());auto *accept=b.CreateSelect(b.CreateICmpNE(b.CreateLoad(b.getInt64Ty(),recordField(3)),b.getInt64(0)),b.getInt64(0),b.CreatePtrToInt(field(1152),b.getInt64Ty()));
  b.CreateStore(input,recordField(1));b.CreateStore(accept,recordField(2));b.CreateStore(input,field(1));b.CreateStore(accept,field(2));b.CreateStore(b.CreatePtrToInt(record,b.getInt64Ty()),field(2180));
  b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{record}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  // A private fixed-size record has eight-byte alignment in both array maps.
  auto *copy=Function::Create(FunctionType::get(b.getInt64Ty(),{b.getPtrTy(),b.getPtrTy()},false),GlobalValue::ExternalLinkage,"copy_record",*m);copy->addFnAttr(Attribute::NoInline);
  b.SetInsertPoint(BasicBlock::Create(c,"copy.guard",copy));auto *copyBad=BasicBlock::Create(c,"copy.null",copy),*copyReady=BasicBlock::Create(c,"copy.ready",copy);
  b.CreateCondBr(b.CreateOr(b.CreateICmpEQ(copy->getArg(0),ConstantPointerNull::get(b.getPtrTy())),b.CreateICmpEQ(copy->getArg(1),ConstantPointerNull::get(b.getPtrTy()))),copyBad,copyReady);
  b.SetInsertPoint(copyBad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(copyReady);b.CreateMemCpy(copy->getArg(0),MaybeAlign(8),copy->getArg(1),MaybeAlign(8),layout.bytes);b.CreateRet(b.getInt64(1));describeLayout(*m,*copy,layout);
  auto *copyEntry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"copy_entry",*m);copyEntry->setSection("tc");
  b.SetInsertPoint(BasicBlock::Create(c,"entry",copyEntry));auto *copyKey=b.CreateAlloca(b.getInt32Ty());b.CreateStore(b.getInt32(0),copyKey);
  auto *ca=BasicBlock::Create(c,"from.a",copyEntry),*cb=BasicBlock::Create(c,"from.b",copyEntry),*cj=BasicBlock::Create(c,"join",copyEntry);
  b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(2179)),b.getInt64(0)),ca,cb);
  auto lookPair=[&](BasicBlock *block,Value *from,Value *to){b.SetInsertPoint(block);auto helper=ConstantExpr::getIntToPtr(b.getInt64(1),b.getPtrTy());auto *src=b.CreateCall(lookupType,helper,{from,copyKey}),*dst=b.CreateCall(lookupType,helper,{to,copyKey});b.CreateBr(cj);return std::make_pair(src,dst);};
  auto pa=lookPair(ca,mapA,mapB),pb=lookPair(cb,mapB,mapA);b.SetInsertPoint(cj);auto *src=b.CreatePHI(b.getPtrTy(),2),*dst=b.CreatePHI(b.getPtrTy(),2);src->addIncoming(pa.first,ca);src->addIncoming(pb.first,cb);dst->addIncoming(pa.second,ca);dst->addIncoming(pb.second,cb);
  auto *ceBad=BasicBlock::Create(c,"missing",copyEntry),*ceReady=BasicBlock::Create(c,"ready",copyEntry);b.CreateCondBr(b.CreateOr(b.CreateICmpEQ(src,ConstantPointerNull::get(b.getPtrTy())),b.CreateICmpEQ(dst,ConstantPointerNull::get(b.getPtrTy()))),ceBad,ceReady);
  b.SetInsertPoint(ceBad);b.CreateRet(b.getInt32(3));b.SetInsertPoint(ceReady);b.CreateStore(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),src,4)),field(0));auto *copied=b.CreateCall(copy,{dst,src});b.CreateStore(b.CreatePtrToInt(src,b.getInt64Ty()),field(2181));b.CreateStore(b.CreatePtrToInt(dst,b.getInt64Ty()),field(2182));b.CreateStore(b.CreateAdd(b.CreateLoad(b.getInt64Ty(),field(2183)),b.getInt64(1)),field(2183));b.CreateRet(b.CreateTrunc(copied,b.getInt32Ty()));scalarDebug(*m,*copyEntry,true);
  // Combine the original entry with copy, invalidation and destination selection.
  ValueToValueMapTy combinedMap;auto *combined=CloneFunction(entry,combinedMap);combined->setName("handoff_entry");
  auto *oldReturn=cast<ReturnInst>(combinedMap[ready->getTerminator()]);auto *oldRecord=cast<Value>(combinedMap[record]);auto *joinedKey=cast<Value>(combinedMap[key]);auto *status=oldReturn->getReturnValue();
  b.SetInsertPoint(oldReturn);auto *pending=BasicBlock::Create(c,"pending",combined),*finish=BasicBlock::Create(c,"finish",combined);b.CreateCondBr(b.CreateICmpEQ(status,b.getInt32(0)),pending,finish);oldReturn->eraseFromParent();b.SetInsertPoint(finish);b.CreateRet(status);
  b.SetInsertPoint(pending);auto *which=b.CreateLoad(b.getInt64Ty(),field(2179));auto *fromA=BasicBlock::Create(c,"to.b",combined),*fromB=BasicBlock::Create(c,"to.a",combined),*destJoin=BasicBlock::Create(c,"destination",combined);
  b.CreateCondBr(b.CreateICmpEQ(which,b.getInt64(0)),fromA,fromB);
  auto joinedLookup=[&](BasicBlock *block,Value *map){b.SetInsertPoint(block);auto *value=b.CreateCall(lookupType,ConstantExpr::getIntToPtr(b.getInt64(1),b.getPtrTy()),{map,joinedKey});b.CreateBr(destJoin);return value;};
  auto *destB=joinedLookup(fromA,mapB),*destA=joinedLookup(fromB,mapA);b.SetInsertPoint(destJoin);auto *destination=b.CreatePHI(b.getPtrTy(),2);destination->addIncoming(destB,fromA);destination->addIncoming(destA,fromB);
  auto *joinedBad=BasicBlock::Create(c,"handoff.failed",combined),*joinedReady=BasicBlock::Create(c,"handoff.ready",combined);b.CreateCondBr(b.CreateICmpEQ(destination,ConstantPointerNull::get(b.getPtrTy())),joinedBad,joinedReady);
  b.SetInsertPoint(joinedBad);b.CreateRet(b.getInt32(4));b.SetInsertPoint(joinedReady);auto *oldPhase=b.CreateConstGEP1_64(b.getInt64Ty(),oldRecord,4);b.CreateStore(b.CreateLoad(b.getInt64Ty(),oldPhase),field(0));auto *copiedRecord=b.CreateCall(copy,{destination,oldRecord});auto *publish=BasicBlock::Create(c,"handoff.publish",combined);b.CreateCondBr(b.CreateICmpEQ(copiedRecord,b.getInt64(1)),publish,joinedBad);
  b.SetInsertPoint(publish);b.CreateStore(b.getInt64(99),oldPhase);b.CreateStore(b.CreatePtrToInt(oldRecord,b.getInt64Ty()),field(2181));b.CreateStore(b.CreatePtrToInt(destination,b.getInt64Ty()),field(2182));b.CreateStore(b.CreateAdd(b.CreateLoad(b.getInt64Ty(),field(2183)),b.getInt64(1)),field(2183));b.CreateStore(b.CreateXor(which,b.getInt64(1)),field(2179));b.CreateRet(b.getInt32(0));scalarDebug(*m,*combined,true);
  // The source can outlive this bounded entry; every pending call leaves its
  // progress in the next map. The outer ceiling limits only this invocation.
  entry->eraseFromParent();copyEntry->eraseFromParent();combined->setName("handoff_once");combined->setSection("");combined->setLinkage(GlobalValue::InternalLinkage);combined->addFnAttr(Attribute::NoInline);localContextDebug(*m,*combined);
  bool global=variant>=700;if(global)combined=removeUnusedContext(*m,*combined);
  if(repeats!=8 && repeats!=32 && repeats!=128)report_fatal_error("Unknown entry ceiling");
  auto *repeat=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"repeat_entry",*m);repeat->setSection("tc");auto *start=BasicBlock::Create(c,"entry",repeat),*loop=BasicBlock::Create(c,"repeat",repeat),*again=BasicBlock::Create(c,"pending",repeat),*done=BasicBlock::Create(c,"done",repeat),*yield=BasicBlock::Create(c,"yield",repeat);
  b.SetInsertPoint(start);Value *ceiling=b.getInt32(repeats);BasicBlock *loopStart=start;
  if(dynamic) {
   auto *storeType=cast<StructType>(storage->getValueType());auto *layout=m->getDataLayout().getStructLayout(storeType);
   auto *rawCeiling=b.CreateLoad(b.getInt64Ty(),field(layout->getElementOffset(6)/8));
   auto *valid=BasicBlock::Create(c,"ceiling.valid",repeat),*invalid=BasicBlock::Create(c,"ceiling.invalid",repeat);
   b.CreateCondBr(b.CreateAnd(b.CreateICmpUGE(rawCeiling,b.getInt64(1)),b.CreateICmpULE(rawCeiling,b.getInt64(128))),valid,invalid);
   b.SetInsertPoint(invalid);b.CreateRet(b.getInt32(5));b.SetInsertPoint(valid);ceiling=b.CreateTrunc(rawCeiling,b.getInt32Ty());loopStart=valid;
  }
  b.CreateBr(loop);b.SetInsertPoint(loop);auto *index=b.CreatePHI(b.getInt32Ty(),2);index->addIncoming(b.getInt32(0),loopStart);auto *outcome=global?b.CreateCall(combined,{}):b.CreateCall(combined,{repeat->getArg(0)});
  // Record each executing argument address and selector for the relocation check.
  auto *storeType=cast<StructType>(storage->getValueType());
  auto *storeLayout=m->getDataLayout().getStructLayout(storeType);
  uint64_t tapeOffset=storeLayout->getElementOffset(5);
  auto *tapeType=cast<ArrayType>(storeType->getElementType(5));
  outs()<<"diagnostic_layout,tape_offset,tape_words,store_bytes\n"<<"diagnostic_layout,"<<tapeOffset<<","<<tapeType->getNumElements()<<","<<storeLayout->getSizeInBytes()<<"\n";
  auto *event=b.CreateAdd(b.CreateMul(b.CreateZExt(index,b.getInt64Ty()),b.getInt64(4)),b.getInt64(tapeOffset/8));
  auto eventField=[&](unsigned n){return b.CreateGEP(b.getInt64Ty(),storage,b.CreateAdd(event,b.getInt64(n)));};
  b.CreateStore(b.CreateLoad(b.getInt64Ty(),field(2180)),eventField(0));b.CreateStore(b.CreateLoad(b.getInt64Ty(),field(2179)),eventField(1));b.CreateStore(b.CreateZExt(outcome,b.getInt64Ty()),eventField(2));b.CreateStore(b.CreateLoad(b.getInt64Ty(),field(2183)),eventField(3));auto *next=b.CreateAdd(index,b.getInt32(1));b.CreateStore(b.CreateZExt(next,b.getInt64Ty()),field(3));b.CreateCondBr(b.CreateICmpEQ(outcome,b.getInt32(0)),again,done);
  b.SetInsertPoint(done);b.CreateRet(outcome);b.SetInsertPoint(again);b.CreateCondBr(b.CreateICmpULT(next,ceiling),loop,yield);index->addIncoming(next,again);b.SetInsertPoint(yield);b.CreateRet(b.getInt32(0));scalarDebug(*m,*repeat,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
