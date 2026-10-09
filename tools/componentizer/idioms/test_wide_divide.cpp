// SPDX-License-Identifier: GPL-2.0-only
// Emit host arithmetic controls for the native DIV instruction's defined
// domain. The companion harness compares quotient and remainder to divq.
#include "wide_divide.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <array>
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext context;
  Module module("word-divisor-controls", context);
  auto *word = Type::getInt64Ty(context);
  auto *pair = StructType::get(context, {word, word});
  std::array<uint64_t, 8> divisors{1, 2, 3, 255, 65535, 65536, 0x80000000ULL, 0xffffffffULL};
  for (unsigned index = 0; index < divisors.size(); ++index) {
    auto *function = Function::Create(FunctionType::get(word,
        {word, word, PointerType::getUnqual(context)}, false),
        GlobalValue::ExternalLinkage, "divide_word_" + std::to_string(index), module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    auto *result = x86_effects::divideWideByWord(builder, builder.getInt64(divisors[index]),
        function->getArg(1), function->getArg(0), pair);
    if (!result) return 3;
    builder.CreateStore(builder.CreateExtractValue(result, 1), function->getArg(2));
    builder.CreateRet(builder.CreateExtractValue(result, 0));
    if (function->size() != 1) return 4;
  }
  auto *function = Function::Create(FunctionType::get(word, {word}, false),
      GlobalValue::ExternalLinkage, "excluded", module);
  IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
  for (Value *divisor : {static_cast<Value *>(builder.getInt64(0)),
       static_cast<Value *>(builder.getInt64(0x100000000ULL)),
       static_cast<Value *>(builder.getInt64(UINT64_MAX)),
       static_cast<Value *>(function->getArg(0))}) {
    if (x86_effects::divideWideByWord(builder, divisor, function->getArg(0),
        function->getArg(0), pair) || !function->getEntryBlock().empty()) return 5;
  }
  builder.CreateRet(builder.getInt64(0));
  if (verifyModule(module, &errs())) return 6;
  std::error_code error;
  raw_fd_ostream output(argv[1], error);
  if (error) return 7;
  WriteBitcodeToFile(module, output);
  outs() << "WIDE_WORD_DIVIDE_CONTROLS 8 word divisors, 4 unchanged exclusions\n";
}
