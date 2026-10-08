// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_sources.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks=0;
  auto expect=[&](bool value){++checks;if(!value)std::abort();};
  // Each control starts with the complete source use graph.
  for (unsigned control=0;control<11;++control) {
    LLVMContext context;Module module("CPU selection",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *word=Type::getInt32Ty(context);auto *wide=Type::getInt64Ty(context);
    auto *source=new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,
        ConstantInt::get(word,17),"state");
    source->setAlignment(Align(64));source->setSection(".data..percpu");
    auto *array=ArrayType::get(wide,8);
    auto *table=new GlobalVariable(module,array,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array),"__per_cpu_offset");
    auto *function=Function::Create(FunctionType::get(word,{wide},false),
        GlobalValue::ExternalLinkage,"access",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    auto *index=&*function->arg_begin();
    auto *slot=builder.CreateGEP(array,table,{builder.getInt32(0),index});
    auto *offset=builder.CreateLoad(wide,slot);
    auto *base=ConstantExpr::getPtrToInt(source,wide);
    auto *sum=builder.CreateAdd(offset,base);
    auto *selected=cast<IntToPtrInst>(builder.CreateIntToPtr(sum,builder.getPtrTy()));
    builder.CreateStore(builder.getInt32(23),selected);
    auto *read=builder.CreateLoad(word,selected);
    auto *asmType=FunctionType::get(word,{builder.getPtrTy()},false);
    auto *gs=builder.CreateCall(asmType,InlineAsm::get(asmType,"movl %gs:$1,$0","=r,*m",true),{source});
    gs->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
    builder.CreateRet(builder.CreateAdd(read,gs));
    if(control==1) offset->setVolatile(true);
    if(control==2) offset->setAtomic(AtomicOrdering::Monotonic);
    if(control==3) table->setName("unknown_offset");
    if(control==4) cast<Instruction>(sum)->setOperand(0,index);
    if(control==5) {
      IRBuilder<> extra(gs);extra.CreatePtrToInt(selected,wide); // escape/serialization
    }
    if(control==6) {
      IRBuilder<> extra(gs);extra.CreateLoad(word,source); // ordinary template alias
    }
    if(control==7) {
      IRBuilder<> extra(gs);
      auto *callee=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false),
          GlobalValue::ExternalLinkage,"escape",module);
      extra.CreateCall(callee,{selected});
    }
    if(control==8) {
      IRBuilder<> extra(gs);
      auto *wrong=extra.CreateCall(asmType,InlineAsm::get(asmType,"movl %gs:$1,$0","=r,*m",true),{selected});
      wrong->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
    }
    if(control==9 || control==10) {
      IRBuilder<> extra(read);
      auto *displacement = control==9 ? static_cast<Value *>(extra.getInt64(4)) : index;
      read->setOperand(0,extra.CreateGEP(extra.getInt8Ty(),selected,displacement));
    }
    x86_effects::analyzeCpuStorage(module);
    auto *storage=module.getGlobalVariable("__ebpfos_percpu_state");
    expect(bool(storage)==(control==0));
    expect(bool(source->getMetadata("ebpfos.percpu.gs-only"))==(control==0));
    if(control==0) {
      expect(module.getDataLayout().getTypeAllocSize(storage->getValueType())==512);
      IRBuilder<> effect(gs);
      expect(x86_effects::cpuStorageAddress(effect,source,32,x86_effects::CpuAccess::Read));
      expect(module.getGlobalVariable("__ebpfos_percpu_state")==storage);
      for(auto &block:*function)for(auto &instruction:block)
        expect(!isa<IntToPtrInst>(instruction));
      // Repeat analysis does not create independent state or lose the marker.
      x86_effects::analyzeCpuStorage(module);
      expect(module.getGlobalVariable("__ebpfos_percpu_state")==storage);
    } else expect(!module.getGlobalVariable("__ebpfos_percpu_state"));
    expect(!verifyModule(module,&errs()));
  }
  std::printf("CPU_SELECTION_CHECKS %u\n",checks);
}
