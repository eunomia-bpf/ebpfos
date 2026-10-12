// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
static bool cursorAddress(Module &m,Value *p,Value *cursor,int64_t &offset) {
 return p->getType()->isPointerTy() && GetPointerBaseWithConstantOffset(p,offset,m.getDataLayout())==cursor;
}
static void observe(Module &m,Function &f,bool native,Value *cursor) {
 auto *u64=Type::getInt64Ty(m.getContext());auto read=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64},false));
 auto log=m.getOrInsertFunction(native?"native_event":"probe_event",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));
 SmallVector<Instruction*,32> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses) {
  auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);Value *p=l?l->getPointerOperand():s->getPointerOperand();int64_t offset=0;
  auto *type=l?l->getType():s->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);if(width!=4 && width!=8)report_fatal_error("Unexpected source access width");
  if(cursorAddress(m,p,cursor,offset)) {
   if(offset<0 || offset+width>16)report_fatal_error("Timestamp field outside source output");
   IRBuilder<> b(i->getNextNode());Value *value=l?static_cast<Value*>(l):s->getValueOperand();b.CreateCall(log,{b.getInt64(65536+offset),b.getInt64((width<<1)|(s?256:0)),b.CreateZExtOrBitCast(value,u64)});
  } else {
   if(!l)report_fatal_error("Unexpected source global store");
   Value *base=GetPointerBaseWithConstantOffset(p,offset,m.getDataLayout());auto *g=dyn_cast<GlobalVariable>(base);
   if(!g || (g->getName()!="mg_floor" && g->getName()!="timekeeper_data"))report_fatal_error("Unknown source global read");
   offset+=g->getName()=="mg_floor"?0:64;if(offset<0 || offset+width>2048)report_fatal_error("Fixture global extent exceeded");
   IRBuilder<> b(l);auto *value=b.CreateCall(read,{b.getInt64(offset),b.getInt64(width)});l->replaceAllUsesWith(b.CreateTruncOrBitCast(value,type));l->eraseFromParent();
  }
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static void constantOutput(Module &m,Function &f,GlobalVariable &cursor) {
 SmallVector<std::pair<Instruction*,int64_t>,16> addresses;
 for(auto &bb:f)for(auto &i:bb){int64_t offset=0;if(cursorAddress(m,&i,&cursor,offset))addresses.push_back({&i,offset});}
 for(auto [i,offset]:addresses){auto *p=ConstantExpr::getGetElementPtr(Type::getInt8Ty(m.getContext()),&cursor,ConstantInt::get(Type::getInt64Ty(m.getContext()),offset));i->replaceAllUsesWith(p);i->eraseFromParent();}
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("ktime_get_coarse_real_ts64_mg");auto *outTy=StructType::getTypeByName(c,"struct.timespec64");if(!source || source->arg_size()!=1 || !source->getReturnType()->isVoidTy() || !outTy || m->getDataLayout().getTypeAllocSize(outTy)!=16)return 4;
 auto *tk=m->getGlobalVariable("timekeeper_data"),*floor=m->getGlobalVariable("mg_floor");if(!tk || !floor)return 4;
 outs()<<"input_layout,tk_bytes\nclock_input,"<<m->getDataLayout().getTypeAllocSize(tk->getValueType())<<"\nsource_read,offset,width\n";
 for(auto &bb:*source)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)) {
  int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(l->getPointerOperand(),offset,m->getDataLayout());if(base==tk || base==floor)outs()<<base->getName()<<","<<offset+(base==tk?64:0)<<","<<m->getDataLayout().getTypeStoreSize(l->getType())<<"\n";
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;clearDebug(*source);
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("clock_traced");traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*traced);observe(*m,*traced,true,traced->getArg(0));
  source->setName("clock_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->removeFnAttr("fentry-call");
  auto *input=new GlobalVariable(*m,ArrayType::get(Type::getInt8Ty(c),2048),false,GlobalValue::ExternalLinkage,nullptr,"clock_input");input->setAlignment(Align(64));
  if(64+m->getDataLayout().getTypeAllocSize(tk->getValueType())>2048)report_fatal_error("Native fixture extent exceeded");
  auto *base=ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),64));tk->replaceAllUsesWith(base);floor->replaceAllUsesWith(input);tk->eraseFromParent();floor->eraseFromParent();
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"clock_step":"clock_original",*m);
  auto *output=new GlobalVariable(*m,outTy,false,GlobalValue::ExternalLinkage,nullptr,"output_cell");IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=output;SmallVector<ReturnInst*,4> returns;
  CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  for(auto *ret:returns){IRBuilder<> at(ret);at.CreateRet(at.getInt64(0));ret->eraseFromParent();}observe(*m,*f,false,output);constantOutput(*m,*f,*output);unsigned slots=6;
  if(q)slots=cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto &bb:*f)if(&bb!=bad)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator())){IRBuilder<> r(ret);ret->setOperand(0,r.getInt64(1));}outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,2,2,0,0\n";
  }
  for(auto &bb:*f)for(auto &i:bb)for(auto &use:i.operands()) {int64_t offset=0;if(cursorAddress(*m,use.get(),output,offset)){IRBuilder<> at(&i);use.set(at.CreateGEP(at.getInt8Ty(),f->getArg(0),at.getInt64(slots*8+offset)));}}
  output->removeDeadConstantUsers();if(!output->use_empty())report_fatal_error("Unresolved timestamp address");output->eraseFromParent();slots+=2;clearDebug(*f);describe(*m,*f,slots);outs()<<"record_slots,"<<slots<<"\n";if(slots>128)report_fatal_error("Fixture record extent exceeded");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);
  source->eraseFromParent();tk->removeDeadConstantUsers();floor->removeDeadConstantUsers();if(!tk->use_empty() || !floor->use_empty())report_fatal_error("Unresolved clock globals");tk->eraseFromParent();floor->eraseFromParent();auto *selected=q>1?group(*m,*f,q,slots):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"clock_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(1));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 } else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
