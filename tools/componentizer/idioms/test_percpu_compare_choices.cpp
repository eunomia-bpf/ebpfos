// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_effects.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks=0;
  for (unsigned bits:{8u,16u,32u,64u}) for (unsigned form=0;form<8;++form) {
    LLVMContext context;Module module("finite CPU compare",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto number=[&](unsigned n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),n));};
    unsigned size=form==3?17:form==4?4:2;
    auto *array=ArrayType::get(Type::getIntNTy(context,bits),size);
    auto *global=new GlobalVariable(module,array,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array),"cache");
    global->setSection(".data..percpu");
    global->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{number(1),number(2)}));
    global->setMetadata("ebpfos.percpu.area",MDNode::get(context,{number(1),number(2),number(32),number(4096)}));
    auto *root=new GlobalVariable(module,Type::getInt8Ty(context),false,
        GlobalValue::ExternalLinkage,nullptr,"__percpu_area");
    root->setSection(".ksyms");root->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,{}));
    if(form!=6)module.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(
        MDNode::get(context,{MDString::get(context,"percpu_area_cmpxchg"+std::to_string(bits)),number(123)}));
    auto *function=Function::Create(FunctionType::get(Type::getInt64Ty(context),
        {PointerType::getUnqual(context),Type::getInt64Ty(context)},false),GlobalValue::ExternalLinkage,"compare",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    Value *index=builder.CreateAnd(function->getArg(1),builder.getInt64(form==3?31:form==2?3:1));
    if(form==1)index=function->getArg(1);
    if(form==3)index=builder.CreateURem(function->getArg(1),builder.getInt64(17));
    if(form==4)index=builder.CreateAdd(index,builder.getInt64(1));
    if(form==5) {
      auto *left=BasicBlock::Create(context,"left",function),*right=BasicBlock::Create(context,"right",function),*merge=BasicBlock::Create(context,"merge",function);
      builder.CreateCondBr(builder.CreateICmpEQ(function->getArg(1),builder.getInt64(0)),left,right);
      builder.SetInsertPoint(left);builder.CreateBr(merge);builder.SetInsertPoint(right);builder.CreateBr(merge);builder.SetInsertPoint(merge);
      auto *phi=builder.CreatePHI(builder.getInt64Ty(),2);phi->addIncoming(builder.getInt64(0),left);phi->addIncoming(builder.getInt64(1),right);index=phi;
    }
    if(form==7)index=builder.getInt64(1);
    auto *address=builder.CreateGEP(array,global,{builder.getInt64(0),index});
    auto *placeholder=Function::Create(FunctionType::get(builder.getInt64Ty(),false),GlobalValue::ExternalLinkage,"placeholder",module);
    auto *source=builder.CreateCall(placeholder);builder.CreateRet(source);
    auto *result=x86_effects::cpuNativeCompare(*source,address,bits,
        ConstantInt::get(Type::getIntNTy(context,bits),0),ConstantInt::get(Type::getIntNTy(context,bits),1));
    bool expected=form==0 || form==4 || form==5 || form==7;
    if(bool(result)!=expected) {errs()<<"bad form "<<form<<" width "<<bits<<'\n';return 1;}
    if(result) {source->replaceAllUsesWith(result);source->eraseFromParent();}
    unsigned calls=0;SmallVector<unsigned,4> offsets;
    for(auto &block:*function)for(auto &instruction:block)if(auto *call=dyn_cast<CallInst>(&instruction))
      if(auto *record=call->getMetadata("ebpfos.koperation.percpu-cmpxchg")) {
        ++calls;offsets.push_back(mdconst::extract<ConstantInt>(record->getOperand(1))->getZExtValue());
        if(call->getArgOperand(0)!=root || call->arg_size()!=3 || !call->getMetadata("ebpfos.koperation.percpu-source"))return 2;
        auto *payload=call->getMetadata("ebpfos.koperation.payload");
        auto *sourceRecord=call->getMetadata("ebpfos.koperation.percpu-source");
        if(mdconst::extract<ConstantInt>(payload->getOperand(0))->getZExtValue()!=offsets.back() ||
            mdconst::extract<ConstantInt>(sourceRecord->getOperand(1))->getZExtValue()+32!=offsets.back())return 6;
      }
    if(calls!=(expected?(form==7?1:form==4?4:2):0)) {errs()<<"wrong calls form "<<form<<" width "<<bits<<" calls "<<calls<<'\n';return 3;}
    if(expected) {
      unsigned first=32,last=first+(form==4?3:1)*bits/8;
      if(form==7)first=last;
      if(offsets.front()!=first || offsets.back()!=last)return 4;
    }
    if(verifyModule(module,&errs()))return 5;
    ++checks;
  }
  std::printf("CPU_COMPARE_CHOICES cases=%u\n",checks);
}
