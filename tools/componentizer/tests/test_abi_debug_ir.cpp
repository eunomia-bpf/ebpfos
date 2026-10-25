// SPDX-License-Identifier: GPL-2.0-only
// Structural regression: linkage repair retains SSA debug values and the CU.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/raw_ostream.h"
#include "../debug_linkage.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 2 && argc != 3) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto *units = module->getNamedMetadata("llvm.dbg.cu");
  auto *function = module->getFunction("original_global");
  if (argc == 3 && function) {
    UseNewDbgInfoFormat = true;
    module->convertToNewDbgValues();
    if (!ebpfos::normalizeDebugLinkage(*function) || verifyModule(*module, &errs()))
      return 1;
    bool found = false;
    for (Instruction &instruction : instructions(function))
      for (DPValue &value : instruction.getDbgValueRange()) {
        auto *scope = value.getVariable()->getScope();
        if (scope->getSubprogram() != function->getSubprogram() &&
            !value.getDebugLoc()->getInlinedAt()) return 1;
        if (scope == function->getSubprogram() &&
            value.getVariable()->getArg() == 1 &&
            value.getVariable()->getType() &&
            value.getVariableLocationOp(0) == function->getArg(0)) found = true;
      }
    if (!found || ebpfos::normalizeDebugLinkage(*function)) {
      errs() << "record argument lost or linkage repair not idempotent\n";
      function->print(errs());
      return 1;
    }
    module->convertFromNewDbgValues();
    if (verifyModule(*module, &errs())) return 1;
  }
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
