// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "fixture.h"
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,8> loads;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i))loads.push_back(l);
 for(auto *l:loads){auto *t=l->getType();unsigned w=m.getDataLayout().getTypeStoreSize(t);if(w!=4 && w!=8)report_fatal_error("Unexpected source read");IRBuilder<> b(l);auto *v=b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(w),b.getInt64(t->isPointerTy())});l->replaceAllUsesWith(t->isPointerTy()?b.CreateIntToPtr(v,t):b.CreateTruncOrBitCast(v,t));l->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("timekeeping_valid_for_hres");auto *tk=m->getGlobalVariable("timekeeper_data");if(!source || !tk || source->arg_size() || !source->getReturnType()->isIntegerTy(32))return 4;
 auto *cs=StructType::getTypeByName(c,"struct.clocksource"),*td=StructType::getTypeByName(c,"struct.tk_data");
 unsigned ptrOffset=m->getDataLayout().getStructLayout(td)->getElementOffset(1),flagOffset=m->getDataLayout().getStructLayout(cs)->getElementOffset(14);
 outs()<<"clock_pointer_offset,"<<ptrOffset<<"\nclock_flags_offset,"<<flagOffset<<"\ntk_bytes,"<<m->getDataLayout().getTypeAllocSize(tk->getValueType())<<"\n";
 if(ptrOffset!=TK_POINTER_OFFSET || flagOffset!=CLOCK_FLAGS_OFFSET)report_fatal_error("Configured fixture layout mismatch");
 clearDebug(*source);source->removeFnAttr("fentry-call");unsigned n=0;for(auto &bb:*source)bb.setName(("hres.bb."+Twine(n++)).str());
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  auto *input=new GlobalVariable(*m,ArrayType::get(Type::getInt8Ty(c),INPUT_BYTES),false,GlobalValue::ExternalLinkage,nullptr,"hres_input");input->setAlignment(Align(64));
  tk->replaceAllUsesWith(ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),TK_OFFSET)));tk->eraseFromParent();
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("hres_traced");observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("hres_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;
  tk->replaceAllUsesWith(ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),ADDRESS_BASE+TK_OFFSET),PointerType::getUnqual(c)));tk->eraseFromParent();observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"hres_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto *r:returns){IRBuilder<> at(r);r->setOperand(0,at.CreateZExt(r->getReturnValue(),at.getInt64Ty()));}
  unsigned slots=6;
  if(q)slots=cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));
   for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));r->setOperand(0,at.getInt64(1));}describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,2,2,0,0\n";
  }
  if(slots>FRAME_WORDS)report_fatal_error("Fixture frame too small");f->setVisibility(GlobalValue::DefaultVisibility);source->dropAllReferences();source->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"hres_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
