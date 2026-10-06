// SPDX-License-Identifier: GPL-2.0-only
// Run with ASan: MC symbol expressions must be consumed before context teardown.
#include "asm_lifter.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;

static void check(unsigned bits, StringRef body, bool expected) {
  LLVMContext context;
  Module module("mc-symbol-lifetime", context);
  auto *pointer = PointerType::get(context, 0);
  auto *word = Type::getInt64Ty(context);
  auto *value = IntegerType::get(context, bits);
  auto *function = Function::Create(FunctionType::get(word, {pointer}, false),
      GlobalValue::ExternalLinkage, "read", module);
  IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
  auto *result = StructType::get(pointer, value, word);
  auto *assembly = InlineAsm::get(
      FunctionType::get(result, {pointer, word, word}, false), body,
      "={ax},={rdx},={rsp},0,i,{rsp},~{dirflag},~{fpsr},~{flags}", true);
  auto *call = builder.CreateCall(assembly,
      {function->getArg(0), builder.getInt64(bits / 8), builder.getInt64(0)});
  builder.CreateRet(builder.CreateZExtOrTrunc(
      builder.CreateExtractValue(call, 1), word));
  assert(asm_lifter::liftUserRead(call, assembly) == expected);
  assert(!verifyModule(module, &errs()));
  unsigned inlineCalls = 0, userReads = 0;
  for (Instruction &inst : instructions(*function))
    if (auto *effect = dyn_cast<CallInst>(&inst)) {
      inlineCalls += isa<InlineAsm>(effect->getCalledOperand());
      auto *constant = dyn_cast<ConstantExpr>(effect->getCalledOperand());
      if (constant && constant->getOpcode() == Instruction::IntToPtr)
        userReads += cast<ConstantInt>(constant->getOperand(0))->equalsInt(112);
    }
  assert(inlineCalls == !expected && userReads == expected);
}

int main() {
  for (unsigned bits : {8U, 16U, 32U, 64U}) {
    check(bits, "call __get_user_nocheck_${4:c}", true);
    check(bits, "callq __get_user_nocheck_${4:c}", true);
    check(bits, "call __other_call_${4:c}", false);
    check(bits, "call __get_user_nocheck_${4:c}+1", false);
    check(bits, "call __get_user_nocheck_${4:c}\nnop", false);
    check(bits, "call __get_user_nocheck_${4:c}\n"
          ".pushsection __ex_table,\"a\"\n.long 0\n.popsection", false);
    check(bits, "call __get_user_nocheck_${4:c}\n.quad 0", false);
  }
  outs() << "MC_LIFETIME_PASS 8 user reads,20 unsupported/addend/section/data forms\n";
}
