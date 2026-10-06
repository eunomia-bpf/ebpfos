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
  if (mode == "cut" || mode == "cut-lifted") {
    Function *root = module->getFunction("good_wrapper"); assert(root && !root->isDeclaration());
    unsigned calls = 0;
    for (Instruction &instruction : instructions(root))
      if (auto *call = dyn_cast<CallInst>(&instruction)) {
        if (mode == "cut" && !isa<InlineAsm>(call->getCalledOperand())) continue;
        if (mode == "cut-lifted" && call->getIntrinsicID() != Intrinsic::not_intrinsic) continue;
        auto *targets = call->getMetadata("ebpfos.indirect.targets"); assert(targets);
        assert(cast<MDString>(targets->getOperand(0))->getString() == "direct-native");
        if (mode == "cut") {
          auto *address = call->getMetadata("ebpfos.asm.native-address"); assert(address);
          assert(mdconst::extract<ConstantInt>(address->getOperand(0))->getZExtValue() == 0x1234);
          auto *effect = call->getMetadata("ebpfos.asm.native-call"); assert(effect);
          auto *callee = cast<Function>(cast<ValueAsMetadata>(effect->getOperand(1))->getValue());
          assert(callee == module->getFunction("wrapper") && callee->isDeclaration());
        } else {
          assert(isa<ConstantExpr>(call->getCalledOperand()));
          assert(cast<ConstantInt>(cast<ConstantExpr>(call->getCalledOperand())->getOperand(0))->getZExtValue() == 0x1234);
        }
        ++calls;
      }
    assert(calls == 1);
    outs() << "STACK_CALL_AST_PASS " << mode << '\n';
    return 0;
  }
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
        records += !!call->getMetadata("ebpfos.asm.native-call");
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
