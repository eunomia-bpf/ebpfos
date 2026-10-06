// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <cassert>
using namespace llvm;
int main(int argc, char **argv) {
  assert(argc == 4);
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[2], error, context); assert(module);
  StringRef mode(argv[1]);
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    unsigned asms = 0, calls = 0, registers = 0, records = 0;
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallInst>(&instruction)) {
        asms += isa<InlineAsm>(call->getCalledOperand());
        calls += call->getCalledFunction() &&
            call->getCalledFunction()->hasFnAttribute("ebpfos.asm.wrapper");
        registers += call->getIntrinsicID() == Intrinsic::read_register ||
                     call->getIntrinsicID() == Intrinsic::write_register;
        records += !!call->getMetadata("ebpfos.asm.source-call");
      }
    bool good = function.getName().starts_with("good");
    if (mode == "annotated") {
      assert(records == unsigned(good));
    } else if (mode == "lifted") {
      assert(calls == unsigned(good));
      assert(asms == unsigned(!good));
      assert(registers == (good && function.getName() != "good_live" ? 0u : 2u));
    }
  }
  if (mode != "original" && mode != "external-source") {
    Function *wrapper = module->getFunction("wrapper");
    assert(wrapper && wrapper->isDeclaration() && wrapper->getReturnType()->isVoidTy());
    assert(!wrapper->arg_size() && wrapper->hasFnAttribute("ebpfos.asm.wrapper"));
  }
  if (mode == "annotated" || mode == "external-source")
    module->setModuleInlineAsm(""); // Same handoff as the cut.
  if (mode == "original" || mode == "lifted") {
    SmallVector<Function *> remove;
    for (Function &function : *module)
      if (!function.isDeclaration()) {
        if (!function.getName().starts_with("good") || function.getName() == "good_live")
          remove.push_back(&function);
        else function.setName((mode == "lifted" ? "lifted_" : "original_") + function.getName());
      }
    for (Function *function : remove) { assert(function->use_empty()); function->eraseFromParent(); }
    if (mode == "lifted") module->setModuleInlineAsm("");
  }
  std::error_code status; raw_fd_ostream output(argv[3], status); assert(!status);
  WriteBitcodeToFile(*module, output);
  outs() << "STACK_CALL_AST_PASS " << mode << '\n';
}
