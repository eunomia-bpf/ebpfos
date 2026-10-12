// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "call_steps.h"
static void tagLoads(Module &m,Function &source) {
 unsigned ordinal=0;for(auto &bb:source)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)) {
  if(!l->getType()->isIntegerTy(8) || ordinal>=2)report_fatal_error("Unexpected source load");
  l->setMetadata("proto.compare.role",MDNode::get(m.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(m.getContext()),1+ordinal++))));
 }if(ordinal!=2)report_fatal_error("Expected both source byte loads");
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64},false));SmallVector<LoadInst*,8> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))loads.push_back(l);
 for(auto *l:loads){auto *tag=l->getMetadata("proto.compare.role");if(!tag)report_fatal_error("Missing source load role");auto role=cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue();IRBuilder<> b(l);auto *v=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(role)}),b.getInt8Ty());l->replaceAllUsesWith(v);l->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}auto *source=m->getFunction("bpf_strncmp"),*callee=m->getFunction("strncmp");
 if(!source || !callee || source->arg_size()!=5 || !source->getReturnType()->isIntegerTy(64) || !callee->getReturnType()->isIntegerTy(32))return 4;
 for(auto *f:{source,callee}){clearDebug(*f);f->removeFnAttr("fentry-call");}tagLoads(*m,*callee);
 StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;unsigned q=variant%100;
 if(mode=="native") {
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("compare_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);observeCalls(*m,*clone,true);
  SmallVector<CallBase*,2> calls;for(auto &bb:*clone)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==callee)calls.push_back(call);if(calls.size()!=1)report_fatal_error("Expected one real source call");InlineFunctionInfo info;if(!InlineFunction(*calls[0],info).isSuccess())report_fatal_error("Cannot observe real callee");clearDebug(*clone);observe(*m,*clone,true);
  source->setName("compare_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);callee->setName("linux_strncmp");callee->setLinkage(GlobalValue::InternalLinkage);
 }else if(mode=="bpf") {
  if(q!=1 && q!=16)return 6;auto *child=captureStep(*m,*callee,"strncmp_step");observe(*m,*child,false);unsigned childSlots=cut(*m,*child);DenseMap<Function*,ChildStep> children;children[callee]={child,childSlots};
  // Root captures the actual five-word Linux helper ABI; unused arguments
  // remain zero. The original source masks its count to u32 and widens i32.
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"compare_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(auto &arg:source->args())map[&arg]=arg.getArgNo()<3?b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),arg.getArgNo()+1)):static_cast<Value*>(b.getInt64(0));SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));
  clearDebug(*f);observeCalls(*m,*f,false);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);unsigned slots=lowerChildCalls(*m,*f,children,true,variant<200);if(slots>128)report_fatal_error("Fixture record too small");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);f->setSection("");source->dropAllReferences();callee->dropAllReferences();source->eraseFromParent();callee->eraseFromParent();auto *selected=q>1?group(*m,*f,q,slots):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"compare_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(1));b.CreateStore(b.CreatePtrToInt(field(1152),b.getInt64Ty()),field(3));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
