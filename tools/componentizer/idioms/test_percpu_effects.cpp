// SPDX-License-Identifier: GPL-2.0-only
// Storage identity, bounds and excluded semantics, using LLVM objects and MC.
#include "percpu_sources.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>

int main() {
  using namespace llvm;
  unsigned checks = 0;
  auto expect = [&](bool condition) { ++checks; if (!condition) std::abort(); };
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
    expect(source->getMetadata("ebpfos.percpu.gs-only"));
    auto *keep = new GlobalVariable(module, builder.getPtrTy(), false,
        GlobalValue::InternalLinkage, source, "addressability");
    keep->setSection(".discard.addressable");
    x86_effects::analyzeCpuStorage(module);
    expect(source->getMetadata("ebpfos.percpu.gs-only"));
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
    expect(source->getMetadata("ebpfos.percpu.gs-only"));
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::LocalRmw));
    expect(!module.getGlobalVariable("__ebpfos_percpu_counter"));
    auto *selected = x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read);
    expect(selected);
    auto *array = module.getGlobalVariable("__ebpfos_percpu_counter");
    expect(array && cast<ArrayType>(array->getValueType())->getNumElements() == 8);
    auto *initial = array->getInitializer()->getAggregateElement(7U);
    if (bits < 64) initial = initial->getAggregateElement(0U);
    expect(initial == source->getInitializer());
    expect(module.getDataLayout().getTypeAllocSize(array->getValueType()) == 64);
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
  LLVMContext context;
  DataLayout layout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *record = StructType::get(context, {Type::getInt64Ty(context), PointerType::get(context, 0)});
  expect(!x86_effects::pointerBytes(record, 0, 8, layout));
  expect(x86_effects::pointerBytes(record, 8, 8, layout));
  expect(x86_effects::pointerBytes(ArrayType::get(record, 2), 16, 16, layout));
  expect(!x86_effects::pointerBytes(ArrayType::get(record, 2), 16, 8, layout));
  std::printf("CPU_EFFECT_CHECKS %u\n", checks);
}
