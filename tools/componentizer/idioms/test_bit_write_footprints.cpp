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
  for (bool locked : {false, true}) for (bool reset : {false, true}) {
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
          function->getArg(0), builder.getInt64(index), reset);
      auto *extract = cast<ExtractValueInst>(result);
      auto *call = cast<CallInst>(extract->getAggregateOperand());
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
  outs() << "BIT_WRITE_FOOTPRINT_CHECKS " << checks
         << " signed word selection, exact span, no manufactured pointer facts\n";
}
