// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "cut.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
#include "call_steps.h"
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto *ptr=PointerType::getUnqual(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64},false));auto writer=m.getOrInsertFunction(native?"native_store":"probe_store",FunctionType::get(u64,{ptr,u64},false));SmallVector<LoadInst*,4> loads;SmallVector<StoreInst*,4> stores;
 for(auto &bb:f)for(auto &i:bb){if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))loads.push_back(l);if(auto *s=dyn_cast<StoreInst>(&i))stores.push_back(s);}
 for(auto *l:loads){IRBuilder<> b(l);auto *v=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64)}),b.getInt8Ty());l->replaceAllUsesWith(v);l->eraseFromParent();}
 for(auto *s:stores){if(!s->getValueOperand()->getType()->isIntegerTy(64))report_fatal_error("Unexpected source store");IRBuilder<> b(s->getNextNode());b.CreateCall(writer,{s->getPointerOperand(),s->getValueOperand()});}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);outs()<<"observed_source,"<<f.getName()<<","<<loads.size()<<","<<stores.size()<<"\n";
}
static void restartCompleted(Function &f) {
 unsigned changed=0;for(auto &bb:f)if(auto *sw=dyn_cast<SwitchInst>(bb.getTerminator())) {
  BasicBlock *initial=nullptr;for(auto item:sw->cases())if(item.getCaseValue()->isZero())initial=item.getCaseSuccessor();if(!initial)report_fatal_error("No initial phase");
  for(auto item:sw->cases())if(item.getCaseSuccessor()->getName()=="already.complete"){item.setSuccessor(initial);changed++;}
 }if(changed!=1)report_fatal_error("Missing complete phase control");
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}auto *source=m->getFunction("_parse_integer"),*callee=m->getFunction("_parse_integer_limit");if(!source || !callee || source->arg_size()!=3 || callee->arg_size()!=4)return 4;
 for(auto *f:{source,callee}){clearDebug(*f);f->removeFnAttr("fentry-call");}unsigned outputArg=writableArgument(*callee);StringRef mode(argv[2]);unsigned variant;if(StringRef(argv[3]).getAsInteger(10,variant))return 5;unsigned q=variant%100;
 if(mode=="native") {
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("parser_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);observeCalls(*m,*clone,*callee,true);SmallVector<CallBase*,2> calls;for(auto &bb:*clone)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==callee)calls.push_back(call);if(calls.size()!=1)report_fatal_error("Expected real callee call");InlineFunctionInfo info;if(!InlineFunction(*calls[0],info).isSuccess())report_fatal_error("Cannot observe real callee");clearDebug(*clone);observe(*m,*clone,true);
  source->setName("parser_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);callee->setName("linux_parse_integer_limit");callee->setLinkage(GlobalValue::InternalLinkage);
 }else if(mode=="bpf") {
  if(q!=1 && q!=16)return 6;auto *child=captureStep(*m,*callee,"parser_child",outputArg);observe(*m,*child,false);unsigned childSlots=cut(*m,*child,1);if(variant>=200)restartCompleted(*child);DenseMap<Function*,ChildStep> children;children[callee]={child,childSlots,outputArg};
  auto *f=Function::Create(child->getFunctionType(),GlobalValue::ExternalLinkage,"parser_parent",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getPtrTy());map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2)),b.getInt32Ty());map[source->getArg(2)]=f->getArg(1);SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}clearDebug(*f);observeCalls(*m,*f,*callee,false);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);unsigned slots=lowerChildCalls(*m,*f,children,true);if(slots>128)report_fatal_error("Fixture record too small");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);f->setSection("");source->dropAllReferences();callee->dropAllReferences();source->eraseFromParent();callee->eraseFromParent();
  auto *parentSelected=q>1?group(*m,*f,q,slots,"parent_group_16"):f;auto *childSelected=q>1?group(*m,*child,q,childSlots,"child_group_16"):child;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"parser_entry",*m);entry->setSection("tc");auto *start=BasicBlock::Create(c,"entry",entry),*parentBlock=BasicBlock::Create(c,"parent",entry),*childBlock=BasicBlock::Create(c,"completed.child",entry);b.SetInsertPoint(start);auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};b.CreateStore(b.CreatePtrToInt(field(128),b.getInt64Ty()),field(1));b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(1157)),b.getInt64(0)),parentBlock,childBlock);b.SetInsertPoint(parentBlock);b.CreateRet(b.CreateTrunc(b.CreateCall(parentSelected,{field(0),field(1417)}),b.getInt32Ty()));b.SetInsertPoint(childBlock);b.CreateRet(b.CreateTrunc(b.CreateCall(childSelected,{field(slots-childSlots),field(1417)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
