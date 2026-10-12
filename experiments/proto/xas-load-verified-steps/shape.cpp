// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
static void inlineSource(Function &f) {
 for(;;){CallInst *selected=nullptr;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction() && !call->getCalledFunction()->isDeclaration())selected=call;
  if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Real source callee could not inline");}
 clearDebug(f);
}
static bool cursorAddress(Module &m,Value *p,Value *cursor,int64_t &offset) {
 return p->getType()->isPointerTy() && GetPointerBaseWithConstantOffset(p,offset,m.getDataLayout())==cursor;
}
static void observe(Module &m,Function &f,bool native,Value *cursor) {
 Type *u64=Type::getInt64Ty(m.getContext()),*voidTy=Type::getVoidTy(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto logger=m.getOrInsertFunction("probe_event",FunctionType::get(voidTy,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction("native_store",FunctionType::get(voidTy,{u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses) {
  bool write=isa<StoreInst>(i);auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);
  Value *p=write?store->getPointerOperand():load->getPointerOperand();int64_t offset=0;bool local=cursorAddress(m,p,cursor,offset);
  if(!native && !write && getUnderlyingObject(p)==f.getArg(0))continue; // adapter fields
  auto *type=write?store->getValueOperand()->getType():load->getType();bool pointer=type->isPointerTy();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=8)report_fatal_error("Unexpected source access width");
  if(write && !local)report_fatal_error("Source store outside cursor");
  if(native) {
   IRBuilder<> b(i);
   if(write){Value *value=store->getValueOperand();value=pointer?b.CreatePtrToInt(value,u64):b.CreateZExtOrBitCast(value,u64);b.CreateCall(writer,{b.CreatePtrToInt(p,u64),value,b.getInt64(width),b.getInt64(pointer)});store->eraseFromParent();}
   else {Value *value=b.CreateCall(reader,{b.CreatePtrToInt(p,u64),b.getInt64(width),b.getInt64(pointer)});value=pointer?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type);load->replaceAllUsesWith(value);load->eraseFromParent();}
  } else if(local) {
   if(offset<0 || offset+width>56)report_fatal_error("Cursor field outside actual source extent");
   IRBuilder<> b(i->getNextNode());Value *value=write?store->getValueOperand():static_cast<Value*>(load);value=pointer?b.CreatePtrToInt(value,u64):b.CreateZExtOrBitCast(value,u64);
   b.CreateCall(logger,{b.getInt64(65536+offset),b.getInt64((width<<1)|pointer|(write?256:0)),value});
  } else {
   IRBuilder<> b(load);Value *value=b.CreateCall(reader,{b.CreatePtrToInt(p,u64),b.getInt64(width),b.getInt64(pointer)});value=pointer?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type);load->replaceAllUsesWith(value);load->eraseFromParent();
  }
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static void constantCursor(Module &m,Function &f,GlobalVariable &cursor) {
 SmallVector<std::pair<Instruction*,int64_t>,16> addresses;
 for(auto &bb:f)for(auto &i:bb){int64_t offset=0;if(cursorAddress(m,&i,&cursor,offset))addresses.push_back({&i,offset});}
 for(auto [i,offset]:addresses){auto *p=ConstantExpr::getGetElementPtr(Type::getInt8Ty(m.getContext()),&cursor,ConstantInt::get(Type::getInt64Ty(m.getContext()),offset));i->replaceAllUsesWith(p);i->eraseFromParent();}
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("xas_load");if(!source || source->arg_size()!=1)return 4;
 auto *cursorTy=StructType::getTypeByName(c,"struct.xa_state");if(!cursorTy || m->getDataLayout().getTypeAllocSize(cursorTy)!=56)report_fatal_error("Unexpected source cursor layout");
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("load_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);
  inlineSource(*traced);observe(*m,*traced,true,traced->getArg(0));
  source->setName("load_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*source);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"load_step":"load_original",*m);
  auto *cursor=new GlobalVariable(*m,cursorTy,false,GlobalValue::ExternalLinkage,nullptr,"cursor_cell");
  auto *capture=BasicBlock::Create(c,"capture",f);IRBuilder<> b(capture);ValueToValueMapTy map;map[source->getArg(0)]=cursor;
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));inlineSource(*f);
  // Inlining adds return paths, so gather the actual exits before changing ABI.
  returns.clear();for(auto &bb:*f)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  observe(*m,*f,false,cursor);constantCursor(*m,*f,*cursor);unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first);IRBuilder<> at(guard);auto *bad=BasicBlock::Create(c,"null.record",f);
   at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto *ret:returns){IRBuilder<> out(ret);out.CreateStore(ret->getReturnValue(),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,out.getInt64(1));}
   outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  for(auto &bb:*f)for(auto &i:bb)for(auto &use:i.operands()) {
   int64_t offset=0;if(cursorAddress(*m,use.get(),cursor,offset)){IRBuilder<> at(&i);use.set(at.CreateGEP(at.getInt8Ty(),f->getArg(0),at.getInt64(slots*8+offset)));}
  }
  cursor->removeDeadConstantUsers();if(!cursor->use_empty())report_fatal_error("Unresolved cursor address");cursor->eraseFromParent();
  slots+=7;if(slots>128)report_fatal_error("Fixture capacity exceeded");clearDebug(*f);describe(*m,*f,slots);outs()<<"record_slots,"<<slots<<"\n";
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);auto *selected=q>1?group(*m,*f,q,slots):f;source->eraseFromParent();auto *start=m->getFunction("xas_start");if(start && start->use_empty())start->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)report_fatal_error("Fixture storage missing");
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"load_entry",*m);entry->setSection("tc");
  auto *begin=BasicBlock::Create(c,"entry",entry),*setup=BasicBlock::Create(c,"setup",entry),*execute=BasicBlock::Create(c,"execute",entry);b.SetInsertPoint(begin);
  auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(0));
  b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(4)),b.getInt64(88)),setup,execute);b.SetInsertPoint(setup);b.CreateRet(b.getInt32(3));b.SetInsertPoint(execute);b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 } else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
