// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/TargetParser/Triple.h"
#include "../scope/callx.h"

namespace ebpfos {
// Stock BPF has immediate helper calls and direct subprogram calls, but no
// call through a register. Check the final IR, after ordinary optimization:
// an open source call may have folded to a real direct call in the meantime.
inline void requireResolvedCalls(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF()) return;
  // Callx mode preserves the original operation. Its
  // field provenance and prototype are checked by the supporting verifier.
  if (ebpfos::scope::usesCallx(module)) {
    ebpfos::scope::preserveCallx(module);
    return;
  }
  unsigned unresolved = 0;
  for (Function &function : module) for (Instruction &instruction : instructions(function)) {
    auto *call = dyn_cast<CallBase>(&instruction);
    if (!call || call->isInlineAsm()) continue;
    auto *target = call->getCalledOperand()->stripPointerCastsAndAliases();
    if (isa<Function>(target)) continue;
    // LLVM represents an immediate BPF helper number as a constant inttoptr.
    // Its validity and argument contract are still checked by stock BPF.
    auto *constant = dyn_cast<ConstantExpr>(call->getCalledOperand());
    if (constant && constant->getOpcode() == Instruction::IntToPtr &&
        isa<ConstantInt>(constant->getOperand(0))) continue;
    ++unresolved;
    errs() << "unresolved indirect call in " << function.getName() << ": ";
    call->getFunctionType()->print(errs());
    if (auto *description = call->getMetadata("ebpfos.unresolved.call"))
      for (const MDOperand &operand : description->operands())
        if (auto *text = dyn_cast_or_null<MDString>(operand)) errs() << " " << text->getString();
    if (auto location = call->getDebugLoc()) errs() << " line=" << location.getLine();
    errs() << '\n';
  }
  if (unresolved) report_fatal_error("unresolved indirect call target set before BPF code generation", false);
}
} // namespace ebpfos
