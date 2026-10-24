// SPDX-License-Identifier: GPL-2.0-only
#include "import_abi.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
static std::string dump(Module &module) {std::string s;raw_string_ostream out(s);module.print(out,nullptr);return s;}
int main() {
 outs()<<"case,restored,source_abi,failed_probe_unchanged,side_effects\n";
 for(unsigned mode=0;mode<23;++mode) {
  LLVMContext context;Module caller("caller",context),provider("provider",context);
  for(Module *m:{&caller,&provider}) {m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");m->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);}
  auto *word=Type::getInt64Ty(context);auto *code=Type::getInt32Ty(context);auto *pointer=PointerType::get(context,0);
  DIBuilder pdebug(provider),cdebug(caller);auto *file=pdebug.createFile("control.c",".");auto *cfile=cdebug.createFile("control.c",".");
  pdebug.createCompileUnit(dwarf::DW_LANG_C11,file,"test",false,"",0);cdebug.createCompileUnit(dwarf::DW_LANG_C11,cfile,"test",false,"",0);
  auto *byte=pdebug.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
  auto *other=pdebug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
  auto *sourcePointer=pdebug.createPointerType(byte,64);auto *wrongPointer=pdebug.createPointerType(other,64);
  auto *unused=pdebug.createBasicType("__ebpfos_unused_argument",64,dwarf::DW_ATE_unsigned);
  auto *encoded=pdebug.createBasicType("__ebpfos_symbol_result",32,dwarf::DW_ATE_unsigned);
  auto *logical=pdebug.createSubroutineType(pdebug.getOrCreateTypeArray({sourcePointer,sourcePointer}));
  auto *physical=pdebug.createSubroutineType(pdebug.getOrCreateTypeArray({encoded,unused}));
  auto *requested=cdebug.createSubroutineType(cdebug.getOrCreateTypeArray({sourcePointer,mode==8?wrongPointer:sourcePointer}));
  auto *fn=Function::Create(FunctionType::get(code,{word},false),GlobalValue::ExternalLinkage,"selected",provider);
  fn->setSubprogram(pdebug.createFunction(file,"selected","selected",file,1,physical,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));
  fn->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{logical}));
  auto *decl=Function::Create(FunctionType::get(mode==17?PointerType::get(context,1):pointer,{pointer},false),GlobalValue::ExternalLinkage,"selected",caller);
  decl->setSubprogram(cdebug.createFunction(cfile,"selected","selected",cfile,1,requested,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  decl->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{requested}));
  new GlobalVariable(caller,pointer,true,GlobalValue::ExternalLinkage,decl,"callbacks");
  auto *bytes=ArrayType::get(Type::getInt8Ty(context),4);auto *data=new GlobalVariable(provider,bytes,mode!=3,mode==4?GlobalValue::PrivateLinkage:GlobalValue::ExternalLinkage,ConstantAggregateZero::get(bytes),"data");
  if(mode==4){data->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);data->setInitializer(ConstantDataArray::getString(context,"abc",true));}
  if(mode==11)data->setLinkage(GlobalValue::WeakAnyLinkage);
  if(mode==15)data->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{}));
  if(mode==12)new GlobalVariable(provider,pointer,true,GlobalValue::ExternalLinkage,fn,"provider_callbacks");
  if(mode==9)fn->setSection(".ksyms");if(mode==10)fn->setCallingConv(CallingConv::Fast);
  if(mode==16)provider.setTargetTriple("x86_64");
  unsigned offset=mode==1?1:mode==2?4:mode==14?5:0;
  std::string descriptor="4:data:"+std::to_string(offset)+";";
  if(mode==5)descriptor+="N;";if(mode==18)descriptor="N;";
  fn->addFnAttr("ebpfos.symbol.results",descriptor);
  auto *effects=new GlobalVariable(provider,word,false,GlobalValue::ExternalLinkage,ConstantInt::get(word,0),"effects");
  IRBuilder<> builder(BasicBlock::Create(context,"entry",fn));auto *load=builder.CreateLoad(word,effects);load->setVolatile(true);
  auto *store=builder.CreateStore(builder.CreateAdd(load,mode==7?static_cast<Value *>(fn->getArg(0)):builder.getInt64(1)),effects);store->setVolatile(true);
  builder.CreateRet(mode==13?static_cast<Value *>(PoisonValue::get(code)):builder.getInt32(mode==6?1:0));
  if(mode==19 || mode==21 || mode==22) {
   auto *bound=Function::Create(fn->getFunctionType(),GlobalValue::ExternalLinkage,"bound",provider);
   IRBuilder<> b(BasicBlock::Create(context,"entry",bound));auto *producer=b.CreateLoad(word,effects);producer->setVolatile(true);
   auto *site=b.CreateCall(fn,{producer});if(mode==21)site->setCallingConv(CallingConv::Fast);
   if(mode==22)site->setTailCallKind(CallInst::TCK_MustTail);b.CreateRet(site);
  }
  if(mode==20) {
   auto *sourceCall=Function::Create(decl->getFunctionType(),GlobalValue::ExternalLinkage,"source_call",caller);
   IRBuilder<> b(BasicBlock::Create(context,"entry",sourceCall));b.CreateRet(b.CreateCall(decl,{sourceCall->getArg(0)}));
  }
  pdebug.finalize();cdebug.finalize();assert(!verifyModule(provider,&errs()));assert(!verifyModule(caller,&errs()));
  std::string before=dump(provider),consumer=dump(caller);bool expected=mode<=4 || mode==18 || mode==19 || mode==20;
  errs()<<"mode="<<mode<<" expected="<<expected<<"\n";bool restored=component_link::compiled_import::restoreCallbackSymbolResult(*decl,*fn);errs()<<"actual="<<restored<<"\n";assert(restored==expected);
  auto *after=provider.getFunction("selected");assert(after);
  assert(!verifyModule(provider,&errs()));assert(!verifyModule(caller,&errs()));assert(consumer==dump(caller));
  unsigned stores=0,loads=0;for(Instruction&i:instructions(after)){stores+=isa<StoreInst>(i);loads+=isa<LoadInst>(i);}assert(stores==1&&loads==1);
  if(expected) {
   assert(after->getFunctionType()==decl->getFunctionType());assert(after->hasFnAttribute("ebpfos.source.callable-registers"));
   auto *value=cast<ReturnInst>(after->back().getTerminator())->getReturnValue();
   if(mode==18)assert(isa<ConstantPointerNull>(value));
   else {int64_t off=0;assert(GetPointerBaseWithConstantOffset(value,off,provider.getDataLayout())==data&&off==offset);}
   if(mode==19) {
    unsigned calls=0,producers=0;auto *bound=provider.getFunction("bound");
    for(Instruction &i:instructions(bound)) {
     if(auto *site=dyn_cast<CallInst>(&i);site && site->getCalledFunction()==after)++calls;
     if(auto *load=dyn_cast<LoadInst>(&i);load && load->isVolatile())++producers;
    }
    assert(calls==1 && producers==1 && cast<ConstantInt>(bound->back().getTerminator()->getOperand(0))->isZero());
   }
  } else assert(before==dump(provider));
  outs()<<mode<<','<<restored<<",1,1,1\n";
 }
 // Symbol imports use the same complete physical shape comparison as the
 // linker. Distinct identified names are harmless; pointer/integer storage,
 // packing, address spaces and element counts are ABI differences.
 for(unsigned mode=0;mode<6;++mode) {
  LLVMContext context;Module caller("caller",context),provider("provider",context);
  for(Module *m:{&caller,&provider}) {m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");m->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);}
  auto *word=Type::getInt64Ty(context);auto *code=Type::getInt32Ty(context);auto *ptr=PointerType::get(context,0);
  auto *shape=StructType::create(context,{word,ptr},"provider.storage");
  SmallVector<Type *,3> fields{word,mode==1?static_cast<Type *>(word):mode==3?static_cast<Type *>(PointerType::get(context,1)):static_cast<Type *>(ptr)};
  if(mode==4)fields.push_back(word);
  auto *other=mode==5?StructType::get(context,fields,false):StructType::create(context,fields,"consumer.storage",mode==2);
  new GlobalVariable(provider,shape,false,GlobalValue::ExternalLinkage,ConstantAggregateZero::get(shape),"data");
  new GlobalVariable(caller,other,false,GlobalValue::ExternalLinkage,nullptr,"data");
  DIBuilder pd(provider),cd(caller);auto *pf=pd.createFile("control.c","."),*cf=cd.createFile("control.c",".");
  pd.createCompileUnit(dwarf::DW_LANG_C11,pf,"test",false,"",0);cd.createCompileUnit(dwarf::DW_LANG_C11,cf,"test",false,"",0);
  auto *byte=pd.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char),*unused=pd.createBasicType("__ebpfos_unused_argument",64,dwarf::DW_ATE_unsigned),*encoded=pd.createBasicType("__ebpfos_symbol_result",32,dwarf::DW_ATE_unsigned);
  auto *pointer=pd.createPointerType(byte,64);auto *logical=pd.createSubroutineType(pd.getOrCreateTypeArray({pointer,pointer}));
  auto *physical=pd.createSubroutineType(pd.getOrCreateTypeArray({encoded,unused}));
  auto *fn=Function::Create(FunctionType::get(code,{word},false),GlobalValue::ExternalLinkage,"selected",provider);
  fn->setSubprogram(pd.createFunction(pf,"selected","selected",pf,1,physical,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));fn->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{logical}));fn->addFnAttr("ebpfos.symbol.results","4:data:0;");
  IRBuilder<> body(BasicBlock::Create(context,"entry",fn));body.CreateRet(body.getInt32(0));
  auto *decl=Function::Create(FunctionType::get(ptr,{ptr},false),GlobalValue::ExternalLinkage,"selected",caller);
  decl->setSubprogram(cd.createFunction(cf,"selected","selected",cf,1,logical,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));decl->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{logical}));
  auto *use=Function::Create(decl->getFunctionType(),GlobalValue::ExternalLinkage,"use",caller);IRBuilder<> b(BasicBlock::Create(context,"entry",use));b.CreateRet(b.CreateCall(decl,{use->getArg(0)}));
  pd.finalize();cd.finalize();std::string before=dump(caller);bool expected=mode==0 || mode==5;
  auto *bound=component_link::compiled_import::bindArgumentResult(*decl,*fn,true);assert(bool(bound)==expected);assert(!verifyModule(caller,&errs()));assert(!verifyModule(provider,&errs()));if(!expected)assert(before==dump(caller));
  outs()<<23+mode<<','<<expected<<",1,1,1\n";
 }

}
