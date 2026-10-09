// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_sources.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks = 0;
  auto expect = [&](bool ok) { ++checks; if (!ok) std::abort(); };
  for (unsigned form = 0; form < 16; ++form) {
    LLVMContext context; Module module("current CPU offset", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *wide = Type::getInt64Ty(context); auto *word = Type::getInt32Ty(context);
    auto *offset = new GlobalVariable(module, wide, false, GlobalValue::ExternalLinkage,
        ConstantInt::get(wide, 0), form == 1 ? "unknown_offset" : "this_cpu_off");
    offset->setSection(form == 2 ? ".data" : ".data..percpu");
    if (form == 14) offset->setConstant(true);
    if (form == 15) offset->setInitializer(nullptr);
    auto *source = new GlobalVariable(module, word, false, GlobalValue::ExternalLinkage,
        ConstantInt::get(word, 7), "state");
    source->setAlignment(Align(64)); source->setSection(".data..percpu");
    auto *array = ArrayType::get(wide, 8);
    new GlobalVariable(module, array, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array), "__per_cpu_offset");
    auto *function = Function::Create(FunctionType::get(wide, false),
        GlobalValue::ExternalLinkage, "access", module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    auto *type = FunctionType::get(wide, {builder.getPtrTy()}, false);
    std::string text = form == 3 ? "movq %fs:$1,$0" :
        form == 4 ? "leaq %gs:$1,$0" : form == 5 ? "movq %gs:8$1,$0" :
        form == 6 ? "movq %gs:$1,$0\naddq $$1,$0" : "movq %gs:$1,$0";
    auto *read = builder.CreateCall(type, InlineAsm::get(type, text,
        form == 7 ? "=r,*m,~{memory}" : "=r,*m,~{dirflag},~{fpsr},~{flags}", form != 13), {offset});
    read->addParamAttr(0, Attribute::get(context, Attribute::ElementType, wide));
    auto *sum = builder.CreateAdd(read, ConstantExpr::getPtrToInt(source, wide));
    auto *view = builder.CreateIntToPtr(sum, builder.getPtrTy());
    Value *address = form == 8 ? builder.CreateGEP(builder.getInt8Ty(), view, builder.getInt64(4)) : view;
    builder.CreateStore(builder.getInt32(23), address);
    auto *value = builder.CreateLoad(word, address);
    if (form == 9) builder.CreatePtrToInt(view, wide);
    if (form == 10) builder.CreateLoad(word, source);
    // Integer observations keep the original offset; the translated access
    // still captures its CPU beside the source read, with no cloned instance.
    Value *result = builder.CreateZExt(value, wide);
    if (form == 11) result = builder.CreateAdd(result, read);
    if (form == 12) {
      auto *other = new GlobalVariable(module, word, false, GlobalValue::ExternalLinkage,
          ConstantInt::get(word, 9), "other"); other->setSection(".data..percpu");
      auto *sum2 = builder.CreateAdd(read, ConstantExpr::getPtrToInt(other, wide));
      auto *view2 = builder.CreateIntToPtr(sum2, builder.getPtrTy());
      result = builder.CreateAdd(result, builder.CreateZExt(builder.CreateLoad(word, view2), wide));
    }
    builder.CreateRet(result);
    bool valid = false; // No fabricated storage while section-base typing is open.
    x86_effects::analyzeCpuStorage(module);
    expect(bool(module.getGlobalVariable("__ebpfos_percpu_state")) == valid);
    unsigned helpers = 0, asmReads = 0, conversions = 0;
    for (auto &block : *function) for (auto &instruction : block) {
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        asmReads += isa<InlineAsm>(call->getCalledOperand());
        helpers += !isa<InlineAsm>(call->getCalledOperand());
      }
      conversions += isa<IntToPtrInst>(instruction);
    }
    expect(helpers == unsigned(valid));
    expect(asmReads == 1);
    expect(conversions == (form == 12 ? 2u : 1u));
    expect(!verifyModule(module, &errs()));
    if (valid) {
      // The captured selection stays before the original read/uses. Repeating
      // analysis neither clones it nor recreates the removed source offset.
      x86_effects::analyzeCpuStorage(module);
      expect(!verifyModule(module, &errs()));
    }
  }
  std::printf("CPU_CURRENT_OFFSET_CHECKS %u\n", checks);
}
