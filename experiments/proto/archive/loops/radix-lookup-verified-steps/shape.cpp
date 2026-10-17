// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
static void observe(Module &m,Function &f,bool native,Value *out0,Value *out1) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_store":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),native?ArrayRef<Type*>({u64,u64,u64}):ArrayRef<Type*>({u64,u64}),false));
 SmallVector<LoadInst*,8> loads;SmallVector<StoreInst*,4> stores;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *load=dyn_cast<LoadInst>(&i);load && (native || getUnderlyingObject(load->getPointerOperand())!=f.getArg(0)))loads.push_back(load);
  if(auto *store=dyn_cast<StoreInst>(&i))stores.push_back(store);
 }
 for(auto *load:loads) {
  auto *type=load->getType();bool pointer=type->isPointerTy();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=8)report_fatal_error("Unexpected source load width");
  IRBuilder<> b(load);Value *v=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(pointer)});
  if(pointer)v=b.CreateIntToPtr(v,type);else if(type!=u64)v=b.CreateTrunc(v,type);load->replaceAllUsesWith(v);load->eraseFromParent();
 }
 for(auto *store:stores) {
  auto *dest=store->getPointerOperand();if(dest!=out0 && dest!=out1)report_fatal_error("Unexpected source store destination");
  IRBuilder<> b(native?store:store->getNextNode());Value *value=b.CreatePtrToInt(store->getValueOperand(),u64),*ordinal=b.getInt64(dest==out0?0:1);
  if(native){b.CreateCall(writer,{b.CreatePtrToInt(dest,u64),value,ordinal});store->eraseFromParent();}
  else b.CreateCall(writer,{value,ordinal});
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("__radix_tree_lookup");if(!source || source->arg_size()!=4)return 4;
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("radix_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);
  clearDebug(*traced);observe(*m,*traced,true,traced->getArg(2),traced->getArg(3));
  source->setName("radix_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*source);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"radix_step":"radix_original",*m);
  auto *capture=BasicBlock::Create(c,"capture",f);IRBuilder<> b(capture);ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2));
  // Temporarily name caller output cells. Once the generic cut determines its
  // spill extent, place them after it and derive each address from the typed
  // record argument at its use. Both outputs are present in this diagnostic.
  GlobalVariable *outputs[2];for(unsigned i=0;i<2;i++){outputs[i]=new GlobalVariable(*m,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,nullptr,"output_cell"+Twine(i));map[source->getArg(i+2)]=outputs[i];}
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  observe(*m,*f,false,outputs[0],outputs[1]);unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first);IRBuilder<> at(guard);auto *bad=BasicBlock::Create(c,"null.record",f);
   at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto *ret:returns){IRBuilder<> out(ret);out.CreateStore(ret->getReturnValue(),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,out.getInt64(1));}
   outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,2,2,0,0\n";
  }
  for(unsigned n=0;n<2;n++) {
   SmallVector<Use*,8> uses;for(auto &use:outputs[n]->uses())uses.push_back(&use);
   for(auto *use:uses){auto *i=cast<Instruction>(use->getUser());IRBuilder<> at(i);use->set(at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),slots+n));}
   outputs[n]->eraseFromParent();
  }
  slots+=2;if(slots>128)report_fatal_error("Fixture record capacity exceeded");clearDebug(*f);describe(*m,*f,slots);outs()<<"record_slots,"<<slots<<"\n";
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);auto *selected=q>1?group(*m,*f,q,slots):f;source->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)report_fatal_error("Fixture storage missing");
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"radix_entry",*m);entry->setSection("tc");
  auto *start=BasicBlock::Create(c,"entry",entry),*setup=BasicBlock::Create(c,"setup",entry),*execute=BasicBlock::Create(c,"execute",entry);b.SetInsertPoint(start);
  auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(0));
  b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(4)),b.getInt64(88)),setup,execute);b.SetInsertPoint(setup);b.CreateRet(b.getInt32(3));b.SetInsertPoint(execute);b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 } else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
