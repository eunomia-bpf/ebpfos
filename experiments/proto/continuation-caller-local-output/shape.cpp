// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "cut.cpp"
#undef main
#include "call_steps.h"
#include "local_objects.h"
static void inlineCalls(Function &f,ArrayRef<Function*> callees){for(auto *callee:callees){SmallVector<CallBase*,4> calls;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==callee)calls.push_back(call);for(auto *call:calls){InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())report_fatal_error("Cannot inline ordinary source call");}}clearDebug(f);}
static void observe(Module &m,Function &f,bool native,unsigned storeKind){
 auto *u64=Type::getInt64Ty(m.getContext());auto *ptr=PointerType::getUnqual(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64},false));auto writer=m.getOrInsertFunction(native?"native_store":"probe_store",FunctionType::get(u64,{ptr,u64,u64},false));auto local=m.getOrInsertFunction(native?"native_local_load":"probe_local_load",FunctionType::get(u64,{u64},false));SmallVector<LoadInst*,8> reads,locals;SmallVector<StoreInst*,4> stores;
 for(auto &bb:f)for(auto &i:bb){if(auto *l=dyn_cast<LoadInst>(&i)){if(l->getType()->isIntegerTy(8) && getUnderlyingObject(l->getPointerOperand())!=m.getGlobalVariable("_ctype"))reads.push_back(l);if(l->getType()->isIntegerTy(64) && isa<AllocaInst>(getUnderlyingObject(l->getPointerOperand())))locals.push_back(l);}if(auto *s=dyn_cast<StoreInst>(&i);s && s->getValueOperand()->getType()->isIntegerTy(64))stores.push_back(s);}
 for(auto *l:reads){IRBuilder<> b(l);auto *value=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64)}),b.getInt8Ty());l->replaceAllUsesWith(value);l->eraseFromParent();}
 for(auto *l:locals){IRBuilder<> b(l->getNextNode());b.CreateCall(local,{l});}
 for(auto *s:stores){unsigned kind=isa<AllocaInst>(getUnderlyingObject(s->getPointerOperand()))?0:storeKind;IRBuilder<> b(s->getNextNode());b.CreateCall(writer,{s->getPointerOperand(),s->getValueOperand(),b.getInt64(kind)});}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);outs()<<"observed_source,"<<f.getName()<<","<<reads.size()<<","<<stores.size()<<","<<locals.size()<<"\n";
}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}auto *source=m->getFunction("_kstrtoull"),*fixup=m->getFunction("_parse_integer_fixup_radix"),*wrapper=m->getFunction("_parse_integer"),*callee=m->getFunction("_parse_integer_limit");if(!source || !fixup || !wrapper || !callee)return 4;for(auto *f:{source,fixup,wrapper,callee}){clearDebug(*f);f->removeFnAttr("fentry-call");}unsigned outputArg=writableArgument(*callee);StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;unsigned q=variant%100;
 if(mode=="native"){
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("parser_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);clone->setCallingConv(CallingConv::C);inlineCalls(*clone,{fixup,wrapper});observeCalls(*m,*clone,*callee,true);inlineCalls(*clone,{callee});observe(*m,*clone,true,1);
  source->setName("parser_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);for(auto *f:{fixup,wrapper,callee})f->setLinkage(GlobalValue::InternalLinkage);
 }else if(mode=="bpf"){
  if(q!=1 && q!=16)return 6;auto *child=captureStep(*m,*callee,"parser_child",outputArg);observe(*m,*child,false,0);unsigned childSlots=cut(*m,*child,1);DenseMap<Function*,ChildStep> children;children[callee]={child,childSlots,outputArg};
  auto *f=captureStep(*m,*source,"parser_parent",2);f->setCallingConv(CallingConv::C);inlineCalls(*f,{fixup,wrapper});observeCalls(*m,*f,*callee,false);observe(*m,*f,false,1);unsigned localWords=liftLocalObjects(*m,*f);unsigned slots=lowerChildCalls(*m,*f,children,true,localWords);if(slots>128)report_fatal_error("Fixture record too small");
  if(variant>=200){unsigned edits=0;for(auto &bb:*f)if(bb.getName().starts_with("call.return")){IRBuilder<> b(&*bb.begin());b.CreateStore(b.getInt64(0),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),7));edits++;}if(edits!=1)report_fatal_error("Expected one resumed child return");}
  auto *selected=q>1?group(*m,*f,q,slots,"parent_group_16"):f;for(auto *dead:{source,fixup,wrapper,callee})dead->dropAllReferences();for(auto *dead:{source,fixup,wrapper,callee})dead->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"parser_entry",*m);entry->setSection("tc");IRBuilder<> b(BasicBlock::Create(c,"entry",entry));auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(1));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0),field(521)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
