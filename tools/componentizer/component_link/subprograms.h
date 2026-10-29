// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "parameter_debug.h"
#include "private_subprograms.h"
#include "typed_memory_writers.h"
#include "../idioms/local_suffix_sets.h"
#include "../idioms/finite_global_loads.h"
#include "../idioms/address_scalar_calls.h"
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "../scope/callx.h"
#include "llvm/TargetParser/Triple.h"

namespace component_link {
// LLVM private symbols may be omitted from ELF. Libbpf needs a FUNC symbol at
// every direct subprogram target. Internal linkage retains the symbol without
// making the helper an independently verified global or changing its body.
inline bool finalizeSubprograms(llvm::Module &module) {
  using namespace llvm;
  bool changed = Triple(module.getTargetTriple()).isBPF() &&
      ebpfos::canonicalizeLocalSuffixSets(module) != 0;
  if (Triple(module.getTargetTriple()).isBPF())
    for (Function &function : module)
      if (unsigned reads = ebpfos::lowerFiniteStackLoads(function)) {
        errs() << "finite_stack_reads " << function.getName() << " reads=" << reads << '\n';
        changed = true;
      }
  if (Triple(module.getTargetTriple()).isBPF())
    if (unsigned calls = ebpfos::inlineAddressScalarCalls(module)) {
      errs() << "address_scalar_calls " << calls << '\n';
      changed = true;
    }
  if (Triple(module.getTargetTriple()).isBPF())
    changed |= ebpfos::scope::preserveCallx(module) != 0;
  changed |= inlineTypedMemoryWriters(module) != 0;
  changed |= ebpfos::finalizeNativeImportNames(module);
  for (Function &function : module) {
    if (function.isDeclaration()) continue;
    // A BTF-global entry is checked with unconstrained scalar registers.
    // Native signext/zeroext attributes promise caller-provided high bits;
    // BTF integer widths do not establish that promise for an independent
    // check. Drop it after optimization/ABI packing so the BPF backend emits
    // the source-width normalization itself. Calls, logical types and static
    // helpers retain their original ABI; no value or pointer authority changes.
    if (Triple(module.getTargetTriple()).isBPF() && !function.hasLocalLinkage())
      for (Argument &argument : function.args())
        if (auto *integer = dyn_cast<IntegerType>(argument.getType());
            integer && integer->getBitWidth() < 64)
          for (auto kind : {Attribute::SExt, Attribute::ZExt})
            if (argument.hasAttribute(kind)) {
              function.removeParamAttr(argument.getArgNo(), kind);
              errs() << "global_argument_extension " << function.getName() << ' '
                     << argument.getArgNo() << ' ' << integer->getBitWidth() << '\n';
              changed = true;
            }
    bool privateHelper = function.hasPrivateLinkage();
    if (privateHelper) {
      function.setLinkage(GlobalValue::InternalLinkage);
      changed = true;
    }
    // A compiled export must remain global when libbpf loads its BTF. Linux
    // LTO's hidden ELF visibility otherwise makes libbpf mark an external
    // definition static, losing its independently checked argument contract.
    // This is the BPF ABI only; private helpers and native visibility stay put.
    if (Triple(module.getTargetTriple()).isBPF() && !function.hasLocalLinkage() &&
        function.getVisibility() != GlobalValue::DefaultVisibility) {
      function.setVisibility(GlobalValue::DefaultVisibility);
      changed = true;
    }
    changed |= ebpfos::normalizeDebugLinkage(function);
    if (auto *scope = function.getSubprogram()) {
      changed |= normalizePrivateParameters(function);
      // ABI lowering can add a parameter to an existing debug signature. The
      // kernel requires every defined FUNC parameter to have a name, including
      // static functions. Preserve the producer's type and existing variables.
      if (!scope->getType()) continue;
      auto signature = scope->getType()->getTypeArray();
      if (signature.size() != function.arg_size() + 1) continue;
      changed |= retainSourceParameters(function);
      DIBuilder debug(module, true);
      SmallVector<Metadata *> retained;
      for (DINode *node : scope->getRetainedNodes()) retained.push_back(node);
      // Unoptimized producers keep formal parameters in dbg intrinsics (or
      // records) without listing them in retainedNodes. Reuse those variables:
      // synthesizing another variable for the same parameter can leave an
      // unattached DWARF DIE and crash normal host and BPF code generation.
      for (Argument &arg : function.args()) {
        bool named = false;
        for (Metadata *node : retained)
          if (auto *variable = dyn_cast<DILocalVariable>(node))
            if (variable->getScope() == scope && variable->getArg() == arg.getArgNo() + 1 &&
                !variable->getName().empty()) named = true;
        auto *type = dyn_cast_or_null<DIType>(signature[arg.getArgNo() + 1]);
        if (named || !type) continue;
        retained.push_back(debug.createParameterVariable(scope,
          "arg" + std::to_string(arg.getArgNo()), arg.getArgNo() + 1,
          scope->getFile(), scope->getLine(), type, false));
        changed = true;
      }
      scope->replaceRetainedNodes(MDTuple::get(module.getContext(), retained));
      debug.finalize();
      continue;
    }
    if (!privateHelper) continue;
    changed |= describePrivateSubprogram(function);
  }
  return changed;
}
} // namespace component_link
