// SPDX-License-Identifier: GPL-2.0-only
#include "../plan/koperation_emitter.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Verifier.h"
#include <array>
using namespace llvm;
int main() {
  unsigned checks = 0;
  auto expect = [&](bool valid, unsigned line = __builtin_LINE()) {
    ++checks;
    if (!valid) { errs() << "bit footprint check " << checks << " line " << line << '\n'; std::abort(); }
  };
  for (unsigned recipe : {2U,3U,4U,5U,6U,7U,8U}) {
    bool locked=recipe==2 || recipe==3;
    bool reset=recipe==3 || recipe==4 || recipe==6;
    LLVMContext context; Module module("bit-string writes", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *function = Function::Create(FunctionType::get(Type::getVoidTy(context),
        {PointerType::getUnqual(context), Type::getInt64Ty(context)}, false),
        GlobalValue::ExternalLinkage, "update", module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    // Negative offsets stay negative: no new source bounds/alignment facts.
    for (int64_t index : std::array<int64_t, 15>{INT64_MIN, -129, -128, -65,
        -64, -1, 0, 1, 63, 64, 65, 127, 128, 129, INT64_MAX}) {
      Value *result = locked ? koperation_data::emitLockedBit64(builder, 123,
          function->getArg(0), builder.getInt64(index), reset) :
          koperation_data::emitLocalBit64(builder, 123,
          function->getArg(0), builder.getInt64(index), reset,recipe>=6,recipe==8);
      auto *call = cast<CallInst>(result);
      expect(ebpfos::koperationFunction(*call)==123);
      auto *assembly = cast<InlineAsm>(call->getCalledOperand());
      expect(assembly->getConstraintString()==
          "={r0},{r1},{r2},~{r3},~{r4},~{r5},~{memory}");
      int64_t offset = 0;
      expect(GetPointerBaseWithConstantOffset(call->getArgOperand(0), offset,
          module.getDataLayout()) == function->getArg(0));
      APInt expected = APInt(64, index).ashr(6).shl(3);
      expect(uint64_t(offset) == expected.getZExtValue());
      expect(cast<ConstantInt>(call->getArgOperand(1))->getZExtValue() == (uint64_t(index) & 63));
      auto access = ebpfos::koperationMemoryAccess(*call, call->getArgOperandUse(0));
      expect(access && access->bytes == 8 && access->writes);
      expect(!ebpfos::koperationMemoryAccess(*call, call->getArgOperandUse(1)));
      if (auto *gep = dyn_cast<GEPOperator>(call->getArgOperand(0))) expect(!gep->isInBounds());
      expect(!function->getArg(0)->hasNonNullAttr());
    }
    auto [selected, bit] = koperation_data::bit64Word(builder,
        function->getArg(0), function->getArg(1));
    auto *gep = cast<GetElementPtrInst>(selected);
    expect(!gep->isInBounds());
    auto *shift = cast<BinaryOperator>(gep->getOperand(1));
    expect(shift->getOpcode() == Instruction::AShr && !shift->isExact());
    expect(cast<ConstantInt>(shift->getOperand(1))->getZExtValue() == 6);
    auto *mask = cast<BinaryOperator>(bit);
    expect(mask->getOpcode() == Instruction::And &&
        cast<ConstantInt>(mask->getOperand(1))->getZExtValue() == 63);
    builder.CreateRetVoid(); expect(!verifyModule(module, &errs()));
  }
  // An arbitrary/default call must retain the conservative argument ABI.
  {
    LLVMContext context;Module module("default clobbers",context);
    auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(context),
        {PointerType::getUnqual(context),Type::getInt64Ty(context)},false),
        GlobalValue::ExternalLinkage,"default_call",module);
    IRBuilder<> b(BasicBlock::Create(context,"entry",f));
    Value *result=koperation_data::emitKoperation(b,123,123,{f->getArg(0),f->getArg(1)},64);
    auto *extract=dyn_cast<ExtractValueInst>(result);expect(extract);
    auto *call=cast<CallInst>(extract->getAggregateOperand());
    expect(cast<InlineAsm>(call->getCalledOperand())->getConstraintString()==
        "={r0},={r1},={r2},1,2,~{r3},~{r4},~{r5},~{memory}");
    expect(ebpfos::koperationFunction(*extract)==123);
    b.CreateRet(result);expect(!verifyModule(module,&errs()));
  }
  outs() << "BIT_WRITE_FOOTPRINT_CHECKS " << checks
         << " signed word selection, exact span, no manufactured pointer facts\n";
}
