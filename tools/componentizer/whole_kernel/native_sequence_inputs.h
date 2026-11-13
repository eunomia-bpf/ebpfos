// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_barrier.h"
#include "../idioms/constant_copy_bytes.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// Inline assembly can name a constant by address (a WARN or BUG entry names its
// file and format strings). The JIT resolves such a symbol by its name in the
// kernel's symbol table, so the name must be the native allocation's. Linking
// units that carry the same native string keeps one copy under that name and
// renames each further copy "name.N"; that copy has no native symbol. Point the
// operand at the copy named without the suffix when it holds the same bytes.
inline void canonicalizeNativeSequenceConstants(llvm::Module &module) {
  using namespace llvm;
  for (Function &function : module) for (Instruction &instruction : instructions(function)) {
    auto *call = dyn_cast<CallBase>(&instruction);
    if (!call || !isa<InlineAsm>(call->getCalledOperand())) continue;
    for (Use &use : call->args()) {
      auto *global = dyn_cast<GlobalVariable>(use.get()->stripPointerCasts());
      if (!global || !global->hasLocalLinkage() || !global->isConstant() || !global->hasInitializer())
        continue;
      // A copied literal retains this object's identity and initializer. Its
      // native record owns the local allocation, so suffix/byte matching to
      // a different global cannot supply its native address.
      if (auto *array = dyn_cast<ArrayType>(global->getValueType());
          array && array->getElementType()->isIntegerTy(8) && permitsConstantPoolCopy(*global))
        continue;
      StringRef name = global->getName();
      size_t dot = name.rfind('.');
      if (dot == StringRef::npos || dot + 1 == name.size() ||
          !all_of(name.drop_front(dot + 1), isDigit))
        continue;
      StringRef base = name.take_front(dot);
      auto *other = module.getGlobalVariable(base, /*AllowInternal=*/true);
      if (other && other != global && other->isConstant() && other->hasInitializer() &&
          other->getInitializer() == global->getInitializer())
        use.set(other);
    }
  }
}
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
              asmPseudoClobber(name))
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
