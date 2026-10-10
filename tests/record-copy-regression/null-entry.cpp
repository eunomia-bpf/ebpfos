// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic caller only: preserve the independently verified Linux body.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto *entry = module->getFunction("__wk_load_test");
  if (!entry) return 1;
  ValueToValueMapTy mapping;
  auto *copy = CloneFunction(entry, mapping);
  copy->setName("__copy_null_test");
  // Keep the cloned entry's emitted FUNC spelling distinct as well.
  if (auto *scope = copy->getSubprogram()) {
    DIBuilder debug(*module, true);
    auto *revised = debug.createFunction(scope->getScope(), copy->getName(),
        copy->getName(), scope->getFile(), scope->getLine(), scope->getType(),
        scope->getScopeLine(), scope->getFlags(), DISubprogram::SPFlagDefinition);
    revised->replaceUnit(scope->getUnit());
    copy->setSubprogram(revised);
    auto *variable = debug.createParameterVariable(revised, "ctx", 1, scope->getFile(), 1,
        cast<DIType>(scope->getType()->getTypeArray()[1]), true);
    IRBuilder<> builder(&*copy->getEntryBlock().getFirstInsertionPt());
    builder.CreateCall(Intrinsic::getDeclaration(module.get(), Intrinsic::dbg_value), {
        MetadataAsValue::get(context, ValueAsMetadata::get(copy->getArg(0))),
        MetadataAsValue::get(context, variable),
        MetadataAsValue::get(context, DIExpression::get(context, {}))});
    for (auto &instruction : instructions(copy))
      instruction.setDebugLoc(DILocation::get(context, 1, 0, revised));
    debug.finalize();
    revised->replaceRetainedNodes(MDTuple::get(context, {variable}));
  }
  unsigned calls = 0;
  for (auto &instruction : instructions(copy))
    if (auto *call = dyn_cast<CallInst>(&instruction))
      if (call->getCalledFunction() &&
          call->getCalledFunction()->getName() == "copy_irq_alloc_info") {
        call->setArgOperand(1, ConstantPointerNull::get(
            cast<PointerType>(call->getArgOperand(1)->getType())));
        ++calls;
      }
  if (calls != 1 || verifyModule(*module, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(argv[2], ec, sys::fs::OF_None);
  if (ec) return 1;
  WriteBitcodeToFile(*module, output);
}
