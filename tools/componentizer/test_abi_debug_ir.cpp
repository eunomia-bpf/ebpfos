// SPDX-License-Identifier: GPL-2.0-only
// Structural regression: linkage repair retains SSA debug values and the CU.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto *units = module->getNamedMetadata("llvm.dbg.cu");
  auto *function = module->getFunction("original_global");
  if (!units || units->getNumOperands() != 1 || !function ||
      !function->getSubprogram() || !function->getSubprogram()->isLocalToUnit())
    return 1;
  if (function->getSubprogram()->getUnit() != units->getOperand(0)) return 1;
  for (Instruction &instruction : instructions(function))
    if (auto *value = dyn_cast<DbgValueInst>(&instruction))
      if (value->getVariable()->getScope() == function->getSubprogram() &&
          value->getVariable()->getType() &&
          value->getValue() == function->getArg(0)) return 0;
  errs() << "source argument's SSA debug value lost\n";
  return 1;
}
