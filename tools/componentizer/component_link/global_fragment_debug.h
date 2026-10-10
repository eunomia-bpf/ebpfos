// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "parameter_debug.h"
#include "source_fragment_type.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Support/raw_ostream.h"

namespace component_link {
// GlobalOpt splits record storage but leaves each scalar's dbg expression
// attached to the original record. LLVM's BTF emitter ignores that fragment
// and emits an oversized VAR. Describe the exact field at the new storage,
// keeping the original source binding separately. No memory access changes.
inline unsigned normalizeGlobalFragments(llvm::Module &module, llvm::DIBuilder &debug) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF()) return 0;
  unsigned changed = 0;
  const DataLayout &layout = module.getDataLayout();
  for (GlobalVariable &global : module.globals()) {
    SmallVector<DIGlobalVariableExpression *, 2> descriptions;
    global.getDebugInfo(descriptions);
    if (descriptions.size() != 1 || !global.getValueType()->isSized()) continue;
    auto *original = descriptions.front();
    auto *variable = original->getVariable();
    auto elements = original->getExpression()->getElements();
    if (elements.size() != 3 || elements[0] != dwarf::DW_OP_LLVM_fragment ||
        !variable->getAnnotations().empty()) continue;
    uint64_t bits = layout.getTypeStoreSizeInBits(global.getValueType());
    if (elements[2] != bits) continue;
    SmallPtrSet<DIType *, 8> seen;
    DIType *field = sourceFragmentField(variable->getType(), elements[1], bits, seen);
    if (!field || !parameterTypeMatches(field, global.getValueType(), layout)) continue;
    auto *projected = debug.createGlobalVariableExpression(variable->getScope(),
        global.getName(), global.getName(), variable->getFile(), variable->getLine(),
        field, global.hasLocalLinkage(), variable->isDefinition(), debug.createExpression(),
        variable->getStaticDataMemberDeclaration(), variable->getTemplateParams(),
        variable->getAlignInBits());
    global.setMetadata("ebpfos.source.global-fragment", original);
    global.setMetadata(LLVMContext::MD_dbg, projected);
    errs() << "global_fragment_abi " << global.getName() << " offset=" << elements[1]
           << " bits=" << bits << '\n';
    ++changed;
  }
  return changed;
}
} // namespace component_link
