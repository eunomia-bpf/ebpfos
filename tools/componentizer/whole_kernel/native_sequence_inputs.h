// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// Source assembly reaching this point has survived the checked IR lifter.
// Earlier target-assembly producers must identify BPF with bpf.asm. This is
// needed even for data directives accepted by both assemblers. KOperations
// and protected BPF calls already have their own structured descriptions.
inline void markNativeSequenceInputs(llvm::Module &module) {
  using namespace llvm;
  for (Function &function : module) for (Instruction &instruction : instructions(function)) {
    auto *call = dyn_cast<CallBase>(&instruction);
    auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
    if (!assembly || call->hasFnAttr("bpf.asm") || call->getMetadata("ebpfos.koperation.func") ||
        call->hasFnAttr("ebpfos.koperation.func") ||
        call->getMetadata("ebpfos.asm.protected-call")) continue;
    bool native = !assembly->getAsmString().empty();
    // An empty statement can still read an architectural register, notably
    // Linux's current stack pointer. Empty compiler barriers need no bytes.
    for (const auto &constraint : assembly->ParseConstraints()) {
      auto architectural = [&](const InlineAsm::ConstraintCodeVector &codes) {
        for (StringRef code : codes) {
          if (!code.starts_with("{") || !code.ends_with("}")) continue;
          StringRef name = code.drop_front().drop_back();
          if (constraint.Type == InlineAsm::isClobber &&
              (name == "memory" || name == "flags" || name == "cc" ||
               name == "dirflag" || name == "fpsr"))
            continue;
          unsigned number;
          StringRef numeric = name;
          if (numeric.consume_front("r") && !numeric.getAsInteger(10, number) && number < 8)
            continue; // existing BPF physical register syntax
          native = true;
        }
      };
      architectural(constraint.Codes);
      for (const auto &alternative : constraint.multipleAlternatives)
        architectural(alternative.Codes);
    }
    if (native) call->addFnAttr(Attribute::get(module.getContext(), "bpf.native-asm"));
  }
}
} // namespace ebpfos
