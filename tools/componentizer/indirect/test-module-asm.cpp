// SPDX-License-Identifier: GPL-2.0-only
// Check instruction/ABI exclusions through LLVM's AST, then execute the IR.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <cassert>
#include <string>
using namespace llvm;
int main(int argc, char **argv) {
  bool debugFixture = argc == 4 && std::string(argv[1]) == "--debug-fixture";
  assert(debugFixture || argc == 3);
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[debugFixture ? 2 : 1], error, context);
  assert(module);
  if (debugFixture) {
    Function *leaf = module->getFunction("asm_return_leaf");
    assert(leaf && !leaf->isDeclaration());
    assert(leaf->getSubprogram() && leaf->getSubprogram()->isDefinition());
    assert(leaf->getSubprogram()->isDistinct());
    auto prototype = leaf->getSubprogram()->getType()->getTypeArray();
    assert(prototype.size() == 1 && !prototype[0]);
    assert(module->getFunction("program")->getSection() == "syscall");
  } else {
  for (StringRef name : {"asm_return", "asm_return_only"}) {
    Function *function = module->getFunction(name);
    assert(function && function->size() == 1);
    assert(function->front().size() == 1);
    auto *instruction = dyn_cast<ReturnInst>(&function->front().front());
    assert(instruction && !instruction->getReturnValue());
  }
  for (StringRef name : {"__SCT__mutable_return", "integer_return", "argument_return",
                        "variadic_return", "fast_return", "never_return",
                        "stack_return", "side_effect", "jump_return",
                        "relocated_return", "relocated_opcode", "straddling_relocation",
                        "unsized_return", "data_return",
                        "untyped_return", "nonexec_return"})
    assert(module->getFunction(name)->isDeclaration());
  }
  // The cut drops module assembly after extracting real LLVM bodies. Do the
  // same here before native diagnostic execution, avoiding duplicate symbols.
  module->setModuleInlineAsm("");
  std::error_code status;
  raw_fd_ostream output(argv[debugFixture ? 3 : 2], status);
  assert(!status);
  WriteBitcodeToFile(*module, output);
  outs() << (debugFixture ? "real C declaration becomes a distinct void BTF definition\n" :
             "2 return effects lifted; 16 unsupported/mutable cases retained\n");
}
