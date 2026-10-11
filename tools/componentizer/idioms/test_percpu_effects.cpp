// SPDX-License-Identifier: GPL-2.0-only
// Storage identity, bounds and excluded semantics, using LLVM objects and MC.
#include "percpu_sources.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>

int main() {
  using namespace llvm;
  unsigned checks = 0;
  auto expect = [&](bool condition) { ++checks; if (!condition) {
    std::fprintf(stderr,"CPU_EFFECT_FAILED check=%u\n",checks);std::abort();
  } };
  for (unsigned bits : {8U, 16U, 32U, 64U}) {
    LLVMContext context; Module module("CPU storage", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *integer = IntegerType::get(context, bits);
    auto *source = new GlobalVariable(module, integer, false, GlobalValue::ExternalLinkage,
        ConstantInt::get(integer, 0x81), "counter");
    source->setSection(".data..percpu"); source->setAlignment(Align(8));
    auto *offsetsType = ArrayType::get(Type::getInt64Ty(context), 8);
    new GlobalVariable(module, offsetsType, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsetsType), "__per_cpu_offset");
    auto *function = Function::Create(FunctionType::get(integer, false),
        GlobalValue::ExternalLinkage, "read", module);
    auto *block = BasicBlock::Create(context, "entry", function);
    IRBuilder<> builder(block);
    auto *type = FunctionType::get(integer, {builder.getPtrTy()}, false);
    std::string suffix = bits == 8 ? "b" : bits == 16 ? "w" : bits == 32 ? "l" : "q";
    auto *assembly = InlineAsm::get(type, "mov"+suffix+" %gs:$1, $0",
        bits == 8 ? "=q,*m" : "=r,*m", true);
    auto *call = builder.CreateCall(type, assembly, {source});
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, integer));
    builder.CreateRet(call);
    IRBuilder<> effect(call);
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read));
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    auto *keep = new GlobalVariable(module, builder.getPtrTy(), false,
        GlobalValue::InternalLinkage, source, "addressability");
    keep->setSection(".discard.addressable");
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    auto *original = call->getCalledOperand();
    call->setCalledOperand(InlineAsm::get(type, "mov"+suffix+" $1, $0",
        bits == 8 ? "=q,*m" : "=r,*m", true));
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    call->setCalledOperand(original);
    if (bits == 64) {
      call->setCalledOperand(InlineAsm::get(type, "leaq %gs:$1, $0", "=r,*m", true));
      x86_effects::analyzeCpuStorage(module);
      expect(!source->getMetadata("ebpfos.percpu.gs-only"));
      call->setCalledOperand(original);
    }
    auto *literalType = FunctionType::get(builder.getVoidTy(), false);
    auto *literal = effect.CreateCall(literalType,
        InlineAsm::get(literalType, "movq %gs:counter, %rax", "~{rax}", true));
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    literal->eraseFromParent();
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::LocalRmw));
    expect(!module.getGlobalVariable("__ebpfos_percpu_counter"));
    auto *selected = x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read);
    expect(!selected);
    expect(!module.getGlobalVariable("__ebpfos_percpu_counter"));
    // The original area, initializer and alignment remain the source object.
    expect(source->getSection()==".data..percpu");
    expect(source->getInitializer()==ConstantInt::get(integer,0x81));
    expect(source->getAlign()==Align(8));
    auto *end = effect.CreateGEP(effect.getInt8Ty(), source, effect.getInt64(bits / 8));
    expect(!x86_effects::cpuStorageAddress(effect, end, bits, x86_effects::CpuAccess::Read));
    auto *count = module.getOrInsertNamedMetadata("ebpfos.cpu.instances");
    count->clearOperands();
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read));
    count->addOperand(MDNode::get(context, ConstantAsMetadata::get(effect.getInt32(8))));
    expect(x86_effects::cpuInstances(module) == 8);
    expect(!verifyModule(module, &errs()));
    // A normal C access elsewhere in the same image prevents privatizing
    // the source into CPU instances, even though this body is a GS read.
    effect.CreateLoad(integer, source);
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read));
  }
  // Even a bounded source index needs original section-base provenance; no
  // private instance array may stand in for that missing producer.
  for (unsigned mask : {1U, 3U}) {
    LLVMContext context; Module module("indexed CPU storage", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> builder(context);
    auto *array = ArrayType::get(builder.getInt64Ty(), 2);
    auto *source = new GlobalVariable(module, array, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array), "indexed");
    source->setSection(".data..percpu"); source->setAlignment(Align(8));
    auto *offsets = ArrayType::get(builder.getInt64Ty(), 4);
    new GlobalVariable(module, offsets, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsets), "__per_cpu_offset");
    auto *function = Function::Create(FunctionType::get(builder.getInt64Ty(),
        {builder.getInt64Ty()}, false), GlobalValue::ExternalLinkage, "read", module);
    builder.SetInsertPoint(BasicBlock::Create(context, "entry", function));
    auto *index = builder.CreateAnd(function->getArg(0), builder.getInt64(mask));
    auto *address = builder.CreateGEP(array, source, {builder.getInt64(0), index});
    auto *type = FunctionType::get(builder.getInt64Ty(), {builder.getPtrTy()}, false);
    auto *call = builder.CreateCall(type, InlineAsm::get(type,
        "movq %gs:$1, $0", "=r,*m", true), {address});
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, builder.getInt64Ty()));
    builder.CreateRet(call);
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    IRBuilder<> effect(call);
    expect(!x86_effects::cpuStorageAddress(effect, address, 64,
        x86_effects::CpuAccess::Read));
    if (mask == 1) {
      effect.CreateLoad(builder.getInt64Ty(), address);
      x86_effects::analyzeCpuStorage(module);
      expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    }
    expect(!verifyModule(module, &errs()));
  }
  LLVMContext context;
  for (unsigned bits : {8U,16U,32U,64U})for (unsigned mode=0;mode<7;++mode) {
    LLVMContext c;Module m("source CPU read choices",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);auto *element=b.getIntNTy(bits);
    auto *array=ArrayType::get(element,4);
    auto *g=new GlobalVariable(m,array,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array),"choices");
    g->setSection(".data..percpu");
    g->setMetadata("ebpfos.percpu.symbol",MDNode::get(c,{
        ConstantAsMetadata::get(b.getInt32(1)),ConstantAsMetadata::get(b.getInt32(2))}));
    m.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(c,{
        MDString::get(c,"percpu_read"+std::to_string(bits)),ConstantAsMetadata::get(b.getInt32(3))}));
    auto *f=Function::Create(FunctionType::get(element,{b.getInt64Ty()},false),
        GlobalValue::ExternalLinkage,"choose",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",f));
    Value *index=f->getArg(0);
    if (mode==0)index=b.CreateAnd(index,b.getInt64(1));
    if (mode==1)index=b.CreateSelect(b.CreateICmpNE(index,b.getInt64(0)),b.getInt64(3),b.getInt64(1));
    if (mode==2)index=b.CreateTrunc(index,b.getInt1Ty());
    if (mode==4)index=b.CreateAnd(index,b.getInt64(7));
    if (mode==5)index=b.CreateAnd(index,b.getInt64(2));
    if (mode==6)index=b.CreateAnd(index,b.getInt64(3));
    Value *address=mode==2 ? b.CreateGEP(element,
        b.CreateGEP(array,g,{b.getInt64(0),b.getInt64(1)}),index) :
        b.CreateGEP(array,g,{b.getInt64(0),index});
    auto *ret=b.CreateRet(ConstantInt::get(element,0));b.SetInsertPoint(ret);
    auto *result=x86_effects::cpuNativeRead(b,address,bits);
    std::fprintf(stderr,"CPU_READ_CHOICE bits=%u mode=%u lowered=%u\n",bits,mode,bool(result));
    expect(bool(result)==(mode<3 || mode==5));
    if(result)ret->setOperand(0,result);
    expect(!verifyModule(m,&errs()));
    unsigned calls=0;
    for(auto &block:*f)for(auto &instruction:block)calls+=isa<CallInst>(instruction);
    expect(calls==((mode<3 || mode==5)?2U:0U));
  }
  DataLayout layout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *record = StructType::get(context, {Type::getInt64Ty(context), PointerType::get(context, 0)});
  expect(!x86_effects::pointerBytes(record, 0, 8, layout));
  expect(x86_effects::pointerBytes(record, 8, 8, layout));
  expect(x86_effects::pointerBytes(ArrayType::get(record, 2), 16, 16, layout));
  expect(!x86_effects::pointerBytes(ArrayType::get(record, 2), 16, 8, layout));
  std::printf("CPU_EFFECT_CHECKS %u\n", checks);
}
