// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "instruction.h"
#include "llvm/IR/InlineAsm.h"
static void observe(Module &m,Function &f,bool hardware,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto prefix=native?"native_":"probe_";
 auto global=m.getOrInsertFunction(std::string(prefix)+"global",FunctionType::get(u64,{u64},false));
 auto port=m.getOrInsertFunction(std::string(prefix)+"port",FunctionType::get(u64,{u64,u64},false));
 auto event=m.getOrInsertFunction("native_event",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 SmallVector<LoadInst*,4> loads;SmallVector<CallInst*,4> ports;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *l=dyn_cast<LoadInst>(&i);l && l->getPointerOperand()==m.getGlobalVariable("pmtmr_ioport"))loads.push_back(l);
  if(auto *call=dyn_cast<CallInst>(&i);call && call->isInlineAsm())ports.push_back(call);
 }
 if(loads.size()!=3 || ports.size()!=3)report_fatal_error("Unexpected source primitive count");
 for(unsigned n=0;n<3;n++) {
  auto *l=loads[n];if(!l->getType()->isIntegerTy(32))report_fatal_error("Unexpected global width");
  if(hardware){IRBuilder<> b(l->getNextNode());b.CreateCall(event,{b.getInt64(0),b.getInt64(n),b.getInt64(4),b.CreateZExt(l,u64)});}
  else {IRBuilder<> b(l);auto *v=b.CreateTrunc(b.CreateCall(global,{b.getInt64(n)}),b.getInt32Ty());l->replaceAllUsesWith(v);l->eraseFromParent();}
  auto *call=ports[n];auto *assembly=cast<InlineAsm>(call->getCalledOperand());
  if(!call->getType()->isIntegerTy(32) || call->arg_size()!=1 || !call->getArgOperand(0)->getType()->isIntegerTy(16) || !assembly->hasSideEffects())report_fatal_error("Unexpected source input ABI");
  if(hardware){IRBuilder<> b(call->getNextNode());b.CreateCall(event,{b.getInt64(1),b.getInt64(n),b.CreateZExt(call->getArgOperand(0),u64),b.CreateZExt(call,u64)});}
  else {IRBuilder<> b(call);auto *v=b.CreateTrunc(b.CreateCall(port,{b.CreateZExt(call->getArgOperand(0),u64),b.getInt64(n)}),b.getInt32Ty());call->replaceAllUsesWith(v);call->eraseFromParent();}
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}decodePorts(argv[5]);
 auto *source=m->getFunction("acpi_pm_read_verified");auto *port=m->getGlobalVariable("pmtmr_ioport");if(!source || !port || source->arg_size() || !source->getReturnType()->isIntegerTy(32))return 4;
 source->removeFnAttr("fentry-call");clearDebug(*source);StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  for(auto name:{"pm_observed","pm_replay"}) {ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName(name);clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*clone);observe(*m,*clone,StringRef(name)=="pm_observed",true);}
  source->setName("pm_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);port->setLinkage(GlobalValue::ExternalLinkage);port->setVisibility(GlobalValue::DefaultVisibility);
 }else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"pm_step":"pm_original",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;SmallVector<ReturnInst*,4> returns;
  CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}observe(*m,*f,false,false);unsigned slots=6;
  if(q)slots=cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));
   for(auto *ret:returns){IRBuilder<> r(ret);r.CreateStore(ret->getReturnValue(),r.CreateConstGEP1_64(r.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,r.getInt64(1));}describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  if(slots>128)report_fatal_error("Fixture record too small");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);source->eraseFromParent();port->removeDeadConstantUsers();if(!port->use_empty())report_fatal_error("Unresolved source port global");port->eraseFromParent();auto *selected=q>1?group(*m,*f,q,slots):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"pm_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{b.CreateConstGEP1_64(b.getInt64Ty(),storage,0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
