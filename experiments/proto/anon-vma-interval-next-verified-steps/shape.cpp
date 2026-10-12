// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i)) {
  // The adapter's typed record accesses are not source hash/list reads.
  if(!native && getUnderlyingObject(load->getPointerOperand())==f.getArg(0))continue;
  loads.push_back(load);
 }
 for(auto *load:loads) {
  auto *type=load->getType();bool pointer=type->isPointerTy();unsigned width=m.getDataLayout().getTypeStoreSize(type);unsigned kind=pointer;
  // Observation normalization only: the actual AND/inttoptr remain untouched.
  for(User *user:load->users())if(auto *mask=dyn_cast<BinaryOperator>(user);mask && mask->getOpcode()==Instruction::And) {
   auto *constant=dyn_cast<ConstantInt>(mask->getOperand(1));
   if(constant && constant->getSExtValue()==-4)
    for(User *masked:mask->users())if(isa<IntToPtrInst>(masked))kind=2;
  }
  if(width!=8)report_fatal_error("Unexpected iterator source read width");
  IRBuilder<> b(load);Value *value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(kind)});
  if(pointer)value=b.CreateIntToPtr(value,type);load->replaceAllUsesWith(value);load->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("anon_vma_interval_tree_iter_next");if(!source || source->arg_size()!=3 || !source->getReturnType()->isPointerTy())return 4;
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("lookup_traced");
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*traced);observe(*m,*traced,true);
  source->setName("lookup_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);
  clearDebug(*source);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"lookup_step":"lookup_original",*m);
  auto *capture=BasicBlock::Create(c,"capture",f);IRBuilder<> b(capture);ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2));
  map[source->getArg(2)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),3));
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);
  b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  // The diagnostic record carries the complete returned address as bits.
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  observe(*m,*f,false);unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first);IRBuilder<> at(guard);
   auto *bad=BasicBlock::Create(c,"null.record",f);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto *ret:returns){IRBuilder<> out(ret);out.CreateStore(ret->getReturnValue(),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,out.getInt64(1));}
   describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,3,3,0,0\n";
  }
  // Kernel source cloning also copies hidden visibility; keep an actual
  // independently verified record interface for the primitive.
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);
  auto *selected=q>1?group(*m,*f,q,slots):f;source->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)report_fatal_error("Fixture storage missing");
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"lookup_entry",*m);entry->setSection("tc");
  auto *start=BasicBlock::Create(c,"entry",entry),*setup=BasicBlock::Create(c,"setup",entry),*execute=BasicBlock::Create(c,"execute",entry);b.SetInsertPoint(start);
  auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};
  b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(0));
  // One setup entry exposes this private map allocation to its controller,
  // which constructs real pointer fields before any source execution.
  b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(4)),b.getInt64(88)),setup,execute);
  b.SetInsertPoint(setup);b.CreateRet(b.getInt32(3));b.SetInsertPoint(execute);b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 } else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
