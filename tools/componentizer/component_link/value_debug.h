// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "parameter_debug.h"
#include "../debug_linkage.h"
#include "llvm/TargetParser/Triple.h"

namespace component_link {
// Clang passes one-field integer wrappers (pgprot_t, kuid_t, etc.) as their
// integer bits. BTF must describe that actual register ABI, while linking must
// retain the original record layout. No SSA value or memory operation changes.
inline llvm::DIType *integerWrapperValue(llvm::DIType *source, llvm::Type *value,
                                       const llvm::DataLayout &layout) {
  using namespace llvm;
  auto *integer = dyn_cast<IntegerType>(value);
  if (!integer || integer->getBitWidth() > 64) return nullptr;
  auto unqualified = [](DIType *type) {
    SmallPtrSet<DIType *, 8> seen;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      auto tag = derived->getTag();
      if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
          tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
      if (!seen.insert(type).second) return static_cast<DIType *>(nullptr);
      type = derived->getBaseType();
    }
    return type;
  };
  DIType *type = unqualified(source), *leaf = nullptr;
  SmallPtrSet<DIType *, 8> seen;
  while (auto *record = dyn_cast_or_null<DICompositeType>(type)) {
    if (record->getTag() != dwarf::DW_TAG_structure_type &&
        record->getTag() != dwarf::DW_TAG_class_type) break;
    if (!seen.insert(record).second || record->isForwardDecl() ||
        record->isTypePassByReference() || record->getElements().size() != 1 ||
        record->getSizeInBits() != layout.getTypeStoreSize(value) * 8) return nullptr;
    auto *member = dyn_cast<DIDerivedType>(record->getElements()[0]);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isBitField() ||
        member->getOffsetInBits() || member->getSizeInBits() != record->getSizeInBits()) return nullptr;
    leaf = member->getBaseType(); type = unqualified(leaf);
  }
  if (!leaf || !parameterTypeMatches(type, value, layout)) return nullptr;
  if (auto *basic = dyn_cast_or_null<DIBasicType>(type)) {
    switch (basic->getEncoding()) {
    case dwarf::DW_ATE_boolean: case dwarf::DW_ATE_signed: case dwarf::DW_ATE_unsigned:
    case dwarf::DW_ATE_signed_char: case dwarf::DW_ATE_unsigned_char: return leaf;
    default: return nullptr;
    }
  }
  auto *enumeration = dyn_cast_or_null<DICompositeType>(type);
  return enumeration && enumeration->getTag() == dwarf::DW_TAG_enumeration_type &&
      !enumeration->isForwardDecl() ? leaf : nullptr;
}

inline bool normalizeIntegerWrapperABI(llvm::Function &function) {
  using namespace llvm;
  Module &module = *function.getParent();
  auto *scope = function.getSubprogram();
  if (!Triple(module.getTargetTriple()).isBPF() || function.isVarArg() ||
      !scope || !scope->getType()) return false;
  auto original = scope->getType()->getTypeArray();
  if (original.size() != function.arg_size() + 1) return false;
  SmallVector<Metadata *, 8> types;
  SmallVector<unsigned, 4> changed;
  for (unsigned i = 0; i < original.size(); ++i) {
    auto *physical = i ? function.getArg(i - 1)->getType() : function.getReturnType();
    auto *source = dyn_cast_or_null<DIType>(original[i]);
    auto *leaf = integerWrapperValue(source, physical, module.getDataLayout());
    types.push_back(leaf ? leaf : source);
    if (leaf) changed.push_back(i);
  }
  if (changed.empty()) return false;
  auto compatibleVariable = [&](DILocalVariable *variable) {
    unsigned index = variable->getArg();
    return variable->getScope() != scope || !is_contained(changed, index) || !index ||
        (variable->getType() == original[index] && variable->getAnnotations().empty());
  };
  for (DINode *node : scope->getRetainedNodes())
    if (auto *variable = dyn_cast<DILocalVariable>(node))
      if (!compatibleVariable(variable)) return false;
  for (Instruction &instruction : instructions(function)) {
    if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction))
      if (!compatibleVariable(value->getVariable())) return false;
    for (DPValue &value : instruction.getDbgValueRange())
      if (!compatibleVariable(value.getVariable())) return false;
  }
  if (!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
  DIBuilder debug(module, true);
  auto *signature = DISubroutineType::get(module.getContext(), scope->getType()->getFlags(),
      scope->getType()->getCC(), debug.getOrCreateTypeArray(types).get());
  if (function.isDeclaration()) {
    function.setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(), scope->getName(),
        scope->getLinkageName(), scope->getFile(), scope->getLine(), signature,
        scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
        scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
        scope->getTemplateParams(), scope->getDeclaration(), nullptr, scope->getThrownTypes(),
        scope->getAnnotations(), scope->getTargetFuncName()));
  } else {
    auto *revised = MDNode::replaceWithDistinct(scope->clone());
    ebpfos::rebaseDebugSubprogram(function, revised); scope = revised;
    DenseMap<DILocalVariable *, DILocalVariable *> variables;
    auto remap = [&](DILocalVariable *variable) {
      if (variable->getScope() != scope || !variable->getArg() ||
          !is_contained(changed, variable->getArg())) return variable;
      auto [found, inserted] = variables.try_emplace(variable, nullptr);
      if (inserted) found->second = DILocalVariable::get(module.getContext(), scope,
          variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
          0, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
      return found->second;
    };
    SmallVector<Metadata *, 8> retained;
    for (DINode *node : scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
    for (Instruction &instruction : instructions(function)) {
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction))
        value->setVariable(remap(value->getVariable()));
      for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
    }
    for (unsigned index : changed) if (index)
      retained.push_back(debug.createParameterVariable(scope,
          "ebpfos_value_arg" + std::to_string(index), index, scope->getFile(), scope->getLine(),
          cast<DIType>(types[index]), false, DINode::FlagArtificial));
    scope->replaceType(signature); scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  }
  debug.finalize();
  errs() << "scalar_value_abi " << function.getName() << " values=" << changed.size() << '\n';
  return true;
}
} // namespace component_link
