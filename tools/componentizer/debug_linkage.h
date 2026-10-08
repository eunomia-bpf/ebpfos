// SPDX-License-Identifier: GPL-2.0-only
// Keep emitted BTF callable visibility consistent with LLVM internalization.
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos {
// Remap local scopes without cloning source types, compile units or SSA values.
class DebugLinkageScopes {
  llvm::DISubprogram *old;
  llvm::LLVMContext &context;
  llvm::DenseMap<llvm::Metadata *, llvm::Metadata *> mapped;
public:
  DebugLinkageScopes(llvm::DISubprogram *source, llvm::DISubprogram *replacement)
      : old(source), context(source->getContext()) { mapped[source] = replacement; }
  llvm::Metadata *map(llvm::Metadata *node) {
    using namespace llvm;
    if (!node) return nullptr;
    auto found = mapped.find(node);
    if (found != mapped.end()) return found->second;
    Metadata *result = node;
    if (auto *block = dyn_cast<DILexicalBlock>(node)) {
      if (block->getSubprogram() == old)
        result = DILexicalBlock::getDistinct(context,
            cast<DILocalScope>(map(block->getScope())), block->getFile(),
            block->getLine(), block->getColumn());
    } else if (auto *file = dyn_cast<DILexicalBlockFile>(node)) {
      if (file->getSubprogram() == old)
        result = DILexicalBlockFile::getDistinct(context,
            cast<DILocalScope>(map(file->getScope())), file->getFile(),
            file->getDiscriminator());
    } else if (auto *location = dyn_cast<DILocation>(node)) {
      auto *scope = cast<DILocalScope>(map(location->getScope()));
      auto *inlined = cast_or_null<DILocation>(map(location->getInlinedAt()));
      if (scope != location->getScope() || inlined != location->getInlinedAt())
        result = DILocation::get(context, location->getLine(), location->getColumn(),
                                scope, inlined, location->isImplicitCode());
    } else if (auto *variable = dyn_cast<DILocalVariable>(node)) {
      auto *scope = cast<DILocalScope>(map(variable->getScope()));
      if (scope != variable->getScope())
        result = DILocalVariable::get(context, scope, variable->getName(),
            variable->getFile(), variable->getLine(), variable->getType(),
            variable->getArg(), variable->getFlags(), variable->getAlignInBits(),
            variable->getAnnotations());
    } else if (auto *label = dyn_cast<DILabel>(node)) {
      auto *scope = cast<DILocalScope>(map(label->getScope()));
      if (scope != label->getScope())
        result = DILabel::get(context, scope, label->getName(), label->getFile(),
                              label->getLine());
    } else if (auto *tuple = dyn_cast<MDTuple>(node)) {
      SmallVector<Metadata *, 8> operands;
      for (const MDOperand &operand : tuple->operands())
        operands.push_back(operand.get());
      auto *replacement = MDTuple::getDistinct(context, operands);
      mapped[node] = replacement;
      for (unsigned index = 0; index < operands.size(); ++index)
        replacement->replaceOperandWith(index, map(operands[index]));
      result = replacement;
    }
    mapped[node] = result;
    return result;
  }
};

inline void rebaseDebugSubprogram(llvm::Function &function,
    llvm::DISubprogram *revised) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  DebugLinkageScopes scopes(scope, revised);
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : scope->getRetainedNodes()) retained.push_back(scopes.map(node));
  revised->replaceRetainedNodes(MDTuple::get(function.getContext(), retained));
  for (Instruction &instruction : instructions(function)) {
    if (auto location = instruction.getDebugLoc())
      instruction.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(location.get()))));
    if (auto *loop = instruction.getMetadata(LLVMContext::MD_loop))
      instruction.setMetadata(LLVMContext::MD_loop, cast<MDNode>(scopes.map(loop)));
    if (auto *variable = dyn_cast<DbgVariableIntrinsic>(&instruction))
      variable->setVariable(cast<DILocalVariable>(scopes.map(variable->getVariable())));
    else if (auto *label = dyn_cast<DbgLabelInst>(&instruction))
      label->setArgOperand(0, MetadataAsValue::get(function.getContext(),
          scopes.map(label->getLabel())));
    for (DPValue &value : instruction.getDbgValueRange()) {
      value.setVariable(cast<DILocalVariable>(scopes.map(value.getVariable())));
      if (auto location = value.getDebugLoc())
        value.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(location.get()))));
    }
  }
  function.setSubprogram(revised);
}

inline bool normalizeDebugLinkage(llvm::Function &function) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (function.isDeclaration() || !scope || !scope->getType() ||
      scope->isLocalToUnit() == function.hasLocalLinkage()) return false;
  auto flags = DISubprogram::DISPFlags(function.hasLocalLinkage() ?
      scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit :
      scope->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit);
  auto *revised = DISubprogram::getDistinct(function.getContext(),
      scope->getScope(), scope->getName(), scope->getLinkageName(), scope->getFile(),
      scope->getLine(), scope->getType(), scope->getScopeLine(),
      scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(),
      scope->getFlags(), flags, scope->getUnit(), scope->getTemplateParams(),
      scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(),
      scope->getTargetFuncName());
  rebaseDebugSubprogram(function, revised);
  return true;
}
} // namespace ebpfos
