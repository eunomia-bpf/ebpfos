// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../archive/loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
#include "call_steps.h"
static void tagLoads(Module &m,Function &root) {
 auto &c=m.getContext();for(auto &f:m)if(&f==&root || f.getName()=="strlen" || f.getName()=="strncmp") {
  unsigned ordinal=0;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)) {
   if(!l->getType()->isIntegerTy(8))report_fatal_error("Unexpected source load width");unsigned role=&f==&root?3:f.getName()=="strlen"?0:f.getName()=="strncmp"?1+ordinal++:99;
   if(role>3)report_fatal_error("Unknown source byte role");l->setMetadata("proto.option.role",MDNode::get(c,ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),role))));
  }
 }
}
static void inlineClosure(Function &f) {
 unsigned count=0;while(true) {
  CallBase *picked=nullptr;for(auto &bb:f){for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction() && (call->getCalledFunction()->getName()=="strlen" || call->getCalledFunction()->getName()=="strncmp")){picked=call;break;}if(picked)break;}
  if(!picked)break;InlineFunctionInfo info;if(!InlineFunction(*picked,info).isSuccess())report_fatal_error("Cannot inline real source callee");count++;
 }
 if(count!=2)report_fatal_error("Expected both real string helper calls");outs()<<"real_helpers_inlined,"<<count<<"\n";
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64},false));SmallVector<LoadInst*,32> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))loads.push_back(l);
 for(auto *l:loads) {
  auto *tag=l->getMetadata("proto.option.role");if(!tag)report_fatal_error("Source byte load lost its role");auto role=cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue();IRBuilder<> b(l);auto *value=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(role)}),b.getInt8Ty());l->replaceAllUsesWith(value);l->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}auto *source=m->getFunction("parse_option_str");if(!source || source->arg_size()!=2 || !source->getReturnType()->isIntegerTy(1))return 4;
 tagLoads(*m,*source);SmallVector<Function*,4> real;for(auto &f:*m)if(&f==source || f.getName()=="strlen" || f.getName()=="strncmp"){if(f.isDeclaration())report_fatal_error("Missing real helper body");clearDebug(f);f.removeFnAttr("fentry-call");real.push_back(&f);}if(real.size()!=3)report_fatal_error("Unexpected selected closure");
 StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;bool separate=variant>=100;unsigned q=separate?variant-100:variant;
 if(mode=="native") {
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("option_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);observeCalls(*m,*clone,true);inlineClosure(*clone);clearDebug(*clone);observe(*m,*clone,true);
  source->setName("option_native");source->setVisibility(GlobalValue::DefaultVisibility);source->setLinkage(GlobalValue::ExternalLinkage);for(auto *f:real)if(f!=source){f->setName("linux_"+f->getName());f->setLinkage(GlobalValue::InternalLinkage);}
 }else if(mode=="bpf") {
  DenseMap<Function*,ChildStep> children;
  if(separate)for(auto *fn:real)if(fn!=source){auto *child=captureStep(*m,*fn,(fn->getName()+"_step").str());observe(*m,*child,false);outs()<<"child_source,"<<fn->getName()<<"\n";unsigned n=cut(*m,*child);children[fn]={child,n};}
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"option_step":"option_original",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++)map[source->getArg(n)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),n+1)),b.getPtrTy());SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}observeCalls(*m,*f,false);if(!separate)inlineClosure(*f);clearDebug(*f);observe(*m,*f,false);unsigned slots=6;
  if(q)slots=separate?lowerChildCalls(*m,*f,children):cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto &bb:*f)if(&bb!=bad)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator())){IRBuilder<> r(ret);r.CreateStore(ret->getReturnValue(),r.CreateConstGEP1_64(r.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,r.getInt64(1));}describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,4,4,0,0\n";
  }
  if(slots>128)report_fatal_error("Fixture record too small");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);f->setSection("");for(auto *fn:real)fn->dropAllReferences();for(auto *fn:real)fn->eraseFromParent();auto *selected=q>1?group(*m,*f,q,slots):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"option_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(1));b.CreateStore(b.CreateSelect(b.CreateICmpNE(b.CreateLoad(b.getInt64Ty(),field(3)),b.getInt64(0)),b.getInt64(0),b.CreatePtrToInt(field(1152),b.getInt64Ty())),field(2));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
