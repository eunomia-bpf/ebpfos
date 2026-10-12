// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
static int globalSlot(StringRef name) {
 if(name=="m_hash_shift")return 0;if(name=="m_hash_mask")return 1;if(name=="mount_hashtable")return 2;return -1;
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)){
  if(!native && getUnderlyingObject(l->getPointerOperand())==f.getArg(0))continue;loads.push_back(l);
 }
 for(auto *l:loads) {
  auto *type=l->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);if(width!=4 && width!=8)report_fatal_error("Unexpected source read width");IRBuilder<> b(l);Value *address=l->getPointerOperand();
  if(!native)if(auto *g=dyn_cast<GlobalVariable>(getUnderlyingObject(address))) {
   int slot=globalSlot(g->getName());if(slot<0)report_fatal_error("Unknown boot global");
   auto *base=b.CreateLoad(u64,f.getArg(0));address=b.CreateIntToPtr(b.CreateAdd(base,b.getInt64(slot*8)),b.getPtrTy());
  }
  auto *value=b.CreateCall(reader,{b.CreatePtrToInt(address,u64),b.getInt64(width),b.getInt64(type->isPointerTy()),b.getInt64(l->isVolatile())});
  l->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));l->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("__lookup_mnt");auto *type=StructType::getTypeByName(c,"struct.mount");if(!source || source->arg_size()!=2 || !source->getReturnType()->isPointerTy() || !type)return 4;
 auto *layout=m->getDataLayout().getStructLayout(type);outs()<<"field,offset,bytes\nmount,0,"<<layout->getSizeInBytes()<<"\nmnt_hash,"<<layout->getElementOffset(0)<<",16\nmnt_parent,"<<layout->getElementOffset(1)<<",8\nmnt_mountpoint,"<<layout->getElementOffset(2)<<",8\nmnt,"<<layout->getElementOffset(3)<<","<<m->getDataLayout().getTypeAllocSize(type->getElementType(3))<<"\n";
 if(layout->getSizeInBytes()>320 || layout->getElementOffset(0)!=0 || layout->getElementOffset(1)!=16 || layout->getElementOffset(2)!=24 || layout->getElementOffset(3)!=32)report_fatal_error("Fixture source layout changed");
 SmallVector<GlobalVariable*,4> globals;for(auto &g:m->globals())if(globalSlot(g.getName())>=0)globals.push_back(&g);if(globals.size()!=3)return 4;
 source->removeFnAttr("fentry-call");StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("lookup_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*traced);observe(*m,*traced,true);
  source->setName("lookup_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*source);
  auto *input=new GlobalVariable(*m,ArrayType::get(Type::getInt8Ty(c),856064),false,GlobalValue::ExternalLinkage,nullptr,"mount_input");input->setAlignment(Align(64));
  for(auto *g:globals){auto *p=ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),globalSlot(g->getName())*8));g->replaceAllUsesWith(p);g->eraseFromParent();}
 }else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"mount_step":"mount_original",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++)map[source->getArg(n)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),n+1)),b.getPtrTy());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}observe(*m,*f,false);unsigned slots=6;
  if(q)slots=cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto *ret:returns){IRBuilder<> out(ret);out.CreateStore(ret->getReturnValue(),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,out.getInt64(1));}describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  outs()<<"record_slots,"<<slots<<"\n";if(slots>128)report_fatal_error("Fixture record too small");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);source->eraseFromParent();
  for(auto *g:globals){g->removeDeadConstantUsers();if(!g->use_empty())report_fatal_error("Unresolved source global");g->eraseFromParent();}
  auto *selected=q>1?group(*m,*f,q,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"mount_entry",*m);entry->setSection("tc");auto *start=BasicBlock::Create(c,"entry",entry),*setup=BasicBlock::Create(c,"setup",entry),*execute=BasicBlock::Create(c,"execute",entry);b.SetInsertPoint(start);
  auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(0));b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(4)),b.getInt64(88)),setup,execute);b.SetInsertPoint(setup);b.CreateRet(b.getInt32(3));b.SetInsertPoint(execute);b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
