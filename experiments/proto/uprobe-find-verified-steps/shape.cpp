// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;for(auto &bb:f)for(auto &i:bb){if(isa<StoreInst>(i))report_fatal_error("Unexpected source store");if(auto *l=dyn_cast<LoadInst>(&i))loads.push_back(l);}
 for(auto *l:loads) {
  auto *type=l->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);if(width!=4 && width!=8)report_fatal_error("Unexpected source read width");
  int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(l->getPointerOperand(),offset,m.getDataLayout());auto *g=dyn_cast<GlobalVariable>(base);
  IRBuilder<> b(l);Value *address;
  if(g) {
   if(g->getName()=="uprobes_tree")offset+=64;
   else if(g->getName()=="uprobes_seqcount")offset+=72;
   else report_fatal_error("Unknown source global");
   address=b.getInt64(0x100000000ULL+offset);
  }else address=b.CreatePtrToInt(l->getPointerOperand(),u64);
  auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});
  l->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));l->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("find_uprobe_rcu");
 if(!source || source->arg_size()!=2 || !source->getReturnType()->isPointerTy())return 4;
 auto *type=StructType::getTypeByName(c,"struct.uprobe");if(!type)return 4;
 auto *layout=m->getDataLayout().getStructLayout(type);
 if(layout->getSizeInBytes()>256 || layout->getElementOffset(0)!=0 || layout->getElementOffset(6)!=128 || layout->getElementOffset(8)!=168)report_fatal_error("Unexpected uprobe layout");
 auto *rb=StructType::getTypeByName(c,"struct.rb_node");if(!rb || m->getDataLayout().getTypeAllocSize(rb)!=24)report_fatal_error("Unexpected tree-node layout");
 outs()<<"uprobe_bytes,"<<layout->getSizeInBytes()<<"\nread_fields,root,64,sequence,72,right,8,left,16,inode,128,offset,168\n";
 auto *tree=m->getGlobalVariable("uprobes_tree"),*seq=m->getGlobalVariable("uprobes_seqcount");if(!tree || !seq)return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event" && f.getName()!="writer_before" && f.getName()!="writer_after"){
  clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("uprobe_traced");observe(*m,*traced,true);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("uprobe_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
  auto *input=new GlobalVariable(*m,ArrayType::get(Type::getInt8Ty(c),65792),false,GlobalValue::ExternalLinkage,nullptr,"uprobe_input");input->setAlignment(Align(64));
  tree->replaceAllUsesWith(ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),64)));
  seq->replaceAllUsesWith(ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),72)));tree->eraseFromParent();seq->eraseFromParent();
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;
  observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"uprobe_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1));
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(4),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(4),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>512)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  tree->removeDeadConstantUsers();seq->removeDeadConstantUsers();if(!tree->use_empty() || !seq->use_empty())report_fatal_error("Unresolved source global");tree->eraseFromParent();seq->eraseFromParent();
  auto *selected=q==16?group(*m,*f,16,slots):f;if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"uprobe_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
