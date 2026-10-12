// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Transforms/Utils/PromoteMemToReg.h"

static void inlineClosure(Function &root) {
 for (;;) {
  CallBase *selected=nullptr;
  for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))
   if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration())selected=call;
  if(!selected)break;
  InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Source helper cannot inline");
 }
 clearDebug(root);SmallVector<AllocaInst*,8> allocas;
 for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))allocas.push_back(a);
 DominatorTree dom(root);PromoteMemToReg(allocas,dom);
 for(auto &bb:root)for(auto &i:bb)if(isa<AllocaInst>(i))report_fatal_error("Source stack address remains");
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto read=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto write=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));
 SmallVector<Instruction*,64> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses) {
  auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);auto *type=l?l->getType():s->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if((width!=4 && width!=8) || (s && !type->isIntegerTy(32)))report_fatal_error("Unexpected source memory access");
  IRBuilder<> b(i);Value *address=b.CreatePtrToInt(l?l->getPointerOperand():s->getPointerOperand(),u64);
  if(l) {auto *value=b.CreateCall(read,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});l->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else b.CreateCall(write,{address,b.getInt64(width),b.CreateZExt(s->getValueOperand(),u64)});
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("pcpu_chunk_refresh_hint");auto *chunk=StructType::getTypeByName(c,"struct.pcpu_chunk");auto *md=StructType::getTypeByName(c,"struct.real_mode_header");if(!source || source->arg_size()!=2 || !chunk || !md)return 4;
 auto &dl=m->getDataLayout();auto *layout=dl.getStructLayout(chunk);
 outs()<<"field,offset,bytes\nchunk,"<<0<<","<<dl.getTypeAllocSize(chunk)<<"\nchunk_md,"<<layout->getElementOffset(2)<<","<<dl.getTypeAllocSize(md)<<"\nmd_blocks,"<<layout->getElementOffset(6)<<",8\nnr_pages,"<<layout->getElementOffset(12)<<",4\n";
 if(dl.getTypeAllocSize(chunk)!=128 || dl.getTypeAllocSize(md)!=32 || layout->getElementOffset(2)!=20 || layout->getElementOffset(6)!=80 || layout->getElementOffset(12)!=108)report_fatal_error("Fixture source layout changed");
 for(auto &f:*m)if(!f.isDeclaration() && (&f==source || f.getName()=="pcpu_block_update" || f.getName()=="pcpu_next_md_free_region")){clearDebug(f);f.removeFnAttr("fentry-call");}
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("hint_observed_body");inlineClosure(*traced);observe(*m,*traced,true);
  auto wrapper=[&](Function &body,StringRef name){auto *f=Function::Create(body.getFunctionType(),GlobalValue::ExternalLinkage,name,*m);IRBuilder<> b(BasicBlock::Create(c,"entry",f));auto *call=b.CreateCall(&body,{f->getArg(0),f->getArg(1)});call->setCallingConv(body.getCallingConv());b.CreateRetVoid();};
  wrapper(*source,"hint_native");wrapper(*traced,"hint_traced");
 } else if(mode=="bpf") {
  inlineClosure(*source);observe(*m,*source,false);
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"hint_step":"hint_original",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",step));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.getInt64(0x100000000ULL),b.getPtrTy());map[source->getArg(1)]=b.CreateICmpNE(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),step->getArg(0),2)),b.getInt64(0));
  SmallVector<ReturnInst*,8> returns;CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));
  for(auto *ret:returns){IRBuilder<> at(ret);at.CreateRet(at.getInt64(0));ret->eraseFromParent();}clearDebug(*step);step->setAttributes(AttributeList());unsigned slots=6;
  if(q)slots=cut(*m,*step);else {
   DominatorTree dom(*step);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
   auto *first=&step->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",step,first),*bad=BasicBlock::Create(c,"null.record",step);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(step->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto &bb:*step)if(&bb!=bad)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))ret->setOperand(0,at.getInt64(1));describe(*m,*step,slots);
  }
  outs()<<"record_slots,"<<slots<<"\n";if(slots>256)report_fatal_error("Fixture record too small");step->setVisibility(GlobalValue::DefaultVisibility);step->setLinkage(GlobalValue::ExternalLinkage);
  // Real callees have been inlined into the selected body, not discarded as stubs.
  SmallVector<Function*,8> erase;for(auto &f:*m)if(!f.isDeclaration() && (&f==source || f.getName()=="pcpu_block_update" || f.getName()=="pcpu_next_md_free_region"))erase.push_back(&f);
  for(auto *f:erase)f->dropAllReferences();for(auto *f:erase)f->eraseFromParent();
  auto *selected=q>1?group(*m,*step,q,slots):step;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"hint_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
