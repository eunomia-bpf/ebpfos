// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "cut.cpp"
#undef main
#include "initialization.h"
#include "call_steps.h"
#include "scalar_storage.h"
#include "local_objects.h"
#include "fixture.h"
#include <cstddef>
static void inlineCalls(Function &f,ArrayRef<Function*> callees){for(auto *callee:callees){SmallVector<CallBase*,4> calls;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==callee)calls.push_back(call);for(auto *call:calls){InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())report_fatal_error("Cannot inline ordinary source call");}}clearDebug(f);}
static void observe(Module &m,Function &f,bool native,unsigned localKind,unsigned externalKind){
 auto *u64=Type::getInt64Ty(m.getContext());auto *ptr=PointerType::getUnqual(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64},false));auto writer64=m.getOrInsertFunction(native?"native_store64":"probe_store64",FunctionType::get(u64,{ptr,u64,u64},false));auto writer32=m.getOrInsertFunction(native?"native_store32":"probe_store32",FunctionType::get(u64,{ptr,u64,u64},false));auto local=m.getOrInsertFunction(native?"native_local_load":"probe_local_load",FunctionType::get(u64,{u64,u64},false));SmallVector<LoadInst*,8> reads,locals;SmallVector<StoreInst*,4> stores;
 for(auto &bb:f)for(auto &i:bb){if(auto *l=dyn_cast<LoadInst>(&i)){if(l->getType()->isIntegerTy(8) && getUnderlyingObject(l->getPointerOperand())!=m.getGlobalVariable("_ctype"))reads.push_back(l);if(l->getType()->isIntegerTy(64) && isa<AllocaInst>(getUnderlyingObject(l->getPointerOperand())))locals.push_back(l);}if(auto *s=dyn_cast<StoreInst>(&i);s && (s->getValueOperand()->getType()->isIntegerTy(64) || (s->getValueOperand()->getType()->isIntegerTy(32) && !isa<AllocaInst>(getUnderlyingObject(s->getPointerOperand())))))stores.push_back(s);}
 for(auto *l:reads){IRBuilder<> b(l);auto *value=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64)}),b.getInt8Ty());l->replaceAllUsesWith(value);l->eraseFromParent();}
 for(auto *l:locals){IRBuilder<> b(l->getNextNode());b.CreateCall(local,{l,b.getInt64(localKind)});}
 for(auto *s:stores){unsigned kind=isa<AllocaInst>(getUnderlyingObject(s->getPointerOperand()))?localKind:externalKind;IRBuilder<> b(s->getNextNode());bool wide=s->getValueOperand()->getType()->isIntegerTy(64);b.CreateCall(wide?writer64:writer32,{s->getPointerOperand(),b.CreateZExtOrTrunc(s->getValueOperand(),u64),b.getInt64(kind)});}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);outs()<<"observed_source,"<<f.getName()<<","<<reads.size()<<","<<stores.size()<<","<<locals.size()<<"\n";
}
static Function *copySource(Function *source,StringRef name){ValueToValueMapTy map;auto *f=CloneFunction(source,map);f->setName(name);f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);f->setCallingConv(CallingConv::C);return f;}
static void replaceCalls(Function &f,Function *source,Function *replacement){for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==source){call->setCalledFunction(replacement);call->setCallingConv(replacement->getCallingConv());}}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *outer=m->getFunction("kstrtoll"),*prefix=m->getFunction("kstrtoull"),*inner=m->getFunction("_kstrtoull"),*fixup=m->getFunction("_parse_integer_fixup_radix"),*wrapper=m->getFunction("_parse_integer"),*leaf=m->getFunction("_parse_integer_limit");if(!outer || !prefix || !inner || !fixup || !wrapper || !leaf)return 4;for(auto *f:{outer,prefix,inner,fixup,wrapper,leaf}){clearDebug(*f);f->removeFnAttr("fentry-call");}writableArgument(*outer);writableArgument(*inner);unsigned outputArg=writableArgument(*leaf);StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;unsigned q=variant%100;MinimalInitialization=true;
 if(mode=="native"){
  auto *observedLeaf=copySource(leaf,"leaf_observed");observe(*m,*observedLeaf,true,1,1);
  auto *observedInner=copySource(inner,"inner_observed");inlineCalls(*observedInner,{fixup,wrapper});observeCalls(*m,*observedInner,*leaf,true,2);observe(*m,*observedInner,true,1,0);replaceCalls(*observedInner,leaf,observedLeaf);inlineCalls(*observedInner,{observedLeaf});
  auto *f=copySource(outer,"parser_observed");inlineCalls(*f,{prefix});observeCalls(*m,*f,*inner,true,0);observe(*m,*f,true,0,2);replaceCalls(*f,inner,observedInner);inlineCalls(*f,{observedInner});observedInner->eraseFromParent();observedLeaf->eraseFromParent();
  outer->setName("parser_native");outer->setLinkage(GlobalValue::ExternalLinkage);outer->setVisibility(GlobalValue::DefaultVisibility);outer->setCallingConv(CallingConv::C);for(auto *f:{prefix,inner,fixup,wrapper,leaf})f->setLinkage(GlobalValue::InternalLinkage);
 }else if(mode=="bpf"){
  if(q!=1 && q!=16)return 6;auto *child=captureStep(*m,*leaf,"parser_child",outputArg);observe(*m,*child,false,1,1);child->addFnAttr("prototype.output.bits","64");unsigned childSlots=cut(*m,*child,1);childSlots=layoutCarriedValues(*m,*child,childSlots,7,variant>=200);initSummaries[child]=analyzeInitialization(*m,*child,childSlots);DenseMap<Function*,ChildStep> children;children[leaf]={child,childSlots,outputArg};
  auto *middle=captureStep(*m,*inner,"parser_inner",2);inlineCalls(*middle,{fixup,wrapper});observeCalls(*m,*middle,*leaf,false,2);observe(*m,*middle,false,1,0);middle->addFnAttr("prototype.output.bits","64");unsigned innerWords=liftLocalObjects(*m,*middle),innerSlots=lowerChildCalls(*m,*middle,children,true,innerWords,false);initSummaries[middle]=analyzeInitialization(*m,*middle,innerSlots);children[inner]={middle,innerSlots,2};
  auto *f=captureStep(*m,*outer,"parser_outer",2);inlineCalls(*f,{prefix});observeCalls(*m,*f,*inner,false,0);observe(*m,*f,false,0,2);f->addFnAttr("prototype.output.bits","64");unsigned outerWords=liftLocalObjects(*m,*f),slots=lowerChildCalls(*m,*f,children,true,outerWords,true);if(slots>128)report_fatal_error("Fixture record too small");
  auto *selected=q>1?group(*m,*f,q,slots,"outer_group_16"):f;for(auto *dead:{outer,prefix,inner,fixup,wrapper,leaf})dead->dropAllReferences();for(auto *dead:{outer,prefix,inner,fixup,wrapper,leaf})dead->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"parser_entry",*m);entry->setSection("tc");IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(offsetof(Store,input)/8),b.getInt64Ty()),field(1));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage,field(offsetof(Store,output)/8)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
