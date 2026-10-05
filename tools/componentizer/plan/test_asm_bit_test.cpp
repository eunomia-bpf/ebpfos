// SPDX-License-Identifier: GPL-2.0-only
#include "asm_lifter.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 3) return 1;
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  std::set<std::string> opcodes;
  unsigned lifted = 0, rejected = 0;
  for (Function &function : *module) if (!function.isDeclaration())
    for (Instruction &instruction : make_early_inc_range(instructions(function)))
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
          std::string opcode;
          bool result = asm_lifter::liftMemoryBitTest(call, assembly, &opcode);
          if (result == function.getName().starts_with("negative_")) return 2;
          if (result) { ++lifted; opcodes.insert(opcode); }
          else ++rejected;
        }
  if (opcodes != std::set<std::string>{"BT32mi8", "BT32mr", "BT64mi8", "BT64mr"} ||
      lifted != 8 || rejected != 8 || verifyModule(*module, &errs())) return 3;
  // Negative forms remain for the owning convention/flag lowering; do not
  // send them to BPF codegen in the native-positive differential module.
  SmallVector<Function *> negatives;
  for (Function &function : *module)
    if (function.getName().starts_with("negative_")) negatives.push_back(&function);
  for (Function *function : negatives) function->eraseFromParent();
  std::error_code code;
  raw_fd_ostream output(argv[2], code, sys::fs::OF_None);
  if (code) return 4;
  WriteBitcodeToFile(*module, output);
  outs() << "BIT_TEST_MC_PASS lifted=" << lifted << " rejected=" << rejected
         << " opcodes=4\n";
}
