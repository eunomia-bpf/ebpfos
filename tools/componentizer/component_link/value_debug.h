// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "parameter_debug.h"
#include "../debug_linkage.h"
#include "../idioms/scalar_source_bits.h"
#include "../idioms/integer_result_abi.h"
#include "llvm/TargetParser/Triple.h"

namespace component_link {
// Dead-result elimination may leave a void LLVM body with the original C
// result in its debug signature. Describe the actual no-result ABI, retaining
// the source signature for component linking. No return or call is changed.
inline bool normalizeVoidResultABI(llvm::Function &function) {
  using namespace llvm;
  Module &module = *function.getParent();
  auto *scope = function.getSubprogram();
  if (!Triple(module.getTargetTriple()).isBPF() ||
      !function.getReturnType()->isVoidTy() || !scope || !scope->getType()) return false;
  auto original = scope->getType()->getTypeArray();
  if (!original.size() || !original[0]) return false;
  if (!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
  DIBuilder debug(module, true);
  SmallVector<Metadata *, 8> types(original.begin(), original.end());
  types[0] = nullptr;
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
    ebpfos::rebaseDebugSubprogram(function, revised);
    revised->replaceType(signature);
  }
  debug.finalize();
  errs() << "void_result_abi " << function.getName() << '\n';
  return true;
}

// Stock global subprograms return a scalar register, even when C spells that
// word as a pointer (NULL, ERR_PTR or an untrusted address representation).
// Keep every executable value and the logical source prototype. A trusted
// pointer value in R0 remains a stock rejection; this creates no authority.
inline bool normalizePointerResultABI(llvm::Function &function) {
  using namespace llvm;
  Module &module = *function.getParent();
  auto *scope = function.getSubprogram();
  auto *result = dyn_cast<PointerType>(function.getReturnType());
  const auto &layout = module.getDataLayout();
  if (!Triple(module.getTargetTriple()).isBPF() || !result || result->getAddressSpace() ||
      layout.isNonIntegralPointerType(result) || layout.getPointerSizeInBits(0) != 64 ||
      !scope || !scope->getType()) return false;
  auto original = scope->getType()->getTypeArray();
  if (!original.size() || !parameterTypeMatches(original[0], result, layout)) return false;
  if (!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
  DIBuilder debug(module, true);
  SmallVector<Metadata *, 8> types(original.begin(), original.end());
  types[0] = debug.createBasicType("__ebpfos_address_result", 64, dwarf::DW_ATE_unsigned);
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
    ebpfos::rebaseDebugSubprogram(function, revised);
    revised->replaceType(signature);
  }
  debug.finalize();
  errs() << "pointer_result_abi " << function.getName() << '\n';
  return true;
}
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
      if (!seen.insert(type).second || !derived->getAnnotations().empty())
        return static_cast<DIType *>(nullptr);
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
        !record->getAnnotations().empty() ||
        record->isTypePassByReference() || record->getElements().size() != 1 ||
        record->getSizeInBits() != layout.getTypeStoreSize(value) * 8) return nullptr;
    auto *member = dyn_cast<DIDerivedType>(record->getElements()[0]);
    if (!member || member->getTag() != dwarf::DW_TAG_member || member->isBitField() ||
        !member->getAnnotations().empty() ||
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

// Clang already carries this complete integer-only record in one integer.
// Describe that physical register, retaining the whole logical record for
// linking. Padding, union alternatives and bitfields do not require repacking:
// every existing bit and instruction stays unchanged. Use the same source
// eligibility as scalar argument storage; no pointer payload is scalarized.
inline bool completeIntegerRecord(llvm::DIType *source, unsigned bits) {
  using namespace llvm;
  // Ordinary scalar types already have the right register description.
  SmallPtrSet<DIType *, 8> seen;
  auto *type = source;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty()) return false;
    unsigned tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) return false;
    type = derived->getBaseType();
  }
  auto *record = dyn_cast_or_null<DICompositeType>(type);
  return record && (record->getTag() == dwarf::DW_TAG_structure_type ||
      record->getTag() == dwarf::DW_TAG_class_type ||
      record->getTag() == dwarf::DW_TAG_union_type) && bits && bits <= 64 &&
      ebpfos::scalarSourceWidth(record) == bits;
}

// Clang may split a by-value C record into ordinary LLVM arguments. Recover
// only complete, non-overlapping source fields from exact fragment bindings;
// unions, padding fragments, bitfields and unbound values convey no type here.
// Keep the logical record prototype for linking independently of this ABI.
struct FragmentParameterBinding {
  llvm::DILocalVariable *variable = nullptr;
  llvm::DIType *type = nullptr;
  uint64_t offset = 0, size = 0;
  bool fragment = false;
};
inline bool fragmentParameterBindings(llvm::Function &function,
    llvm::SmallVectorImpl<FragmentParameterBinding> &bindings) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (function.isDeclaration() || function.isVarArg() || !scope || !scope->getType()) return false;
  auto signature = scope->getType()->getTypeArray();
  if (!signature.size()) return false;
  const auto &layout = function.getParent()->getDataLayout();
  if (!function.getReturnType()->isVoidTy() &&
      !parameterTypeMatches(signature[0], function.getReturnType(), layout) &&
      !ebpfos::integerResultBytes(function)) return false;
  using Binding = FragmentParameterBinding;
  bindings.resize(function.arg_size());
  SmallVector<DILocalVariable *, 8> eliminated(signature.size(), nullptr);
  bool conflict = false, fragmented = false;
  auto field = [&](auto &&self, DIType *type, uint64_t offset, uint64_t size,
                   SmallPtrSetImpl<DIType *> &seen) -> DIType * {
    if (!type || !seen.insert(type).second) return nullptr;
    if (auto *derived = dyn_cast<DIDerivedType>(type)) {
      if (!derived->getAnnotations().empty()) return nullptr;
      unsigned tag = derived->getTag();
      if (tag == dwarf::DW_TAG_typedef || tag == dwarf::DW_TAG_const_type ||
          tag == dwarf::DW_TAG_volatile_type || tag == dwarf::DW_TAG_restrict_type)
        return self(self, derived->getBaseType(), offset, size, seen);
    }
    auto *record = dyn_cast<DICompositeType>(type);
    if (!record) {
      bool scalar = type->getTag() == dwarf::DW_TAG_pointer_type;
      if (auto *basic = dyn_cast<DIBasicType>(type))
        scalar |= basic->getEncoding() == dwarf::DW_ATE_boolean ||
            basic->getEncoding() == dwarf::DW_ATE_signed || basic->getEncoding() == dwarf::DW_ATE_unsigned ||
            basic->getEncoding() == dwarf::DW_ATE_signed_char || basic->getEncoding() == dwarf::DW_ATE_unsigned_char;
      return scalar && !offset && type->getSizeInBits() == size ? type : nullptr;
    }
    if (record->getTag() != dwarf::DW_TAG_structure_type &&
        record->getTag() != dwarf::DW_TAG_class_type) return nullptr;
    if (record->isForwardDecl() || record->isTypePassByReference() ||
        !record->getAnnotations().empty() || offset > record->getSizeInBits() ||
        size > record->getSizeInBits() - offset) return nullptr;
    DIDerivedType *selected = nullptr;
    for (DINode *node : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(node);
      if (!member || member->getTag() != dwarf::DW_TAG_member || member->isBitField() ||
          !member->getAnnotations().empty()) return nullptr;
      uint64_t start = member->getOffsetInBits(), length = member->getSizeInBits();
      if (offset >= start && offset - start <= length && size <= length - (offset - start)) {
        if (selected) return nullptr;
        selected = member;
      }
    }
    return selected ? self(self, selected->getBaseType(), offset - selected->getOffsetInBits(), size, seen) : nullptr;
  };
  auto observe = [&](DILocalVariable *variable, DIExpression *expression, Value *value) {
    auto *argument = dyn_cast_or_null<Argument>(value);
    if (!argument && isa_and_nonnull<UndefValue>(value) &&
        !expression->getNumElements() && variable->getScope() == scope &&
        variable->getArg() && variable->getArg() < signature.size() &&
        variable->getType() == signature[variable->getArg()] &&
        variable->getAnnotations().empty()) {
      auto *&previous = eliminated[variable->getArg()];
      if (previous && previous != variable) conflict = true;
      previous = variable;
    }
    if (!argument || argument->getParent() != &function || variable->getScope() != scope ||
        !variable->getArg()) return;
    unsigned sourceIndex = variable->getArg();
    if (sourceIndex >= signature.size() || variable->getType() != signature[sourceIndex] ||
        !variable->getAnnotations().empty()) { conflict = true; return; }
    Binding next; next.variable = variable; next.type = variable->getType();
    if (expression->getNumElements()) {
      auto elements = expression->getElements();
      if (elements.size() != 3 || elements[0] != dwarf::DW_OP_LLVM_fragment) {
        conflict = true; return;
      }
      next.fragment = true; next.offset = elements[1]; next.size = elements[2];
      SmallPtrSet<DIType *, 8> seen;
      next.type = field(field, next.type, next.offset, next.size, seen);
      fragmented = true;
    } else next.size = layout.getTypeSizeInBits(argument->getType());
    if (!next.type || !next.size || !parameterTypeMatches(next.type, argument->getType(), layout)) {
      conflict = true; return;
    }
    Binding &previous = bindings[argument->getArgNo()];
    if (previous.variable && (previous.variable != next.variable || previous.type != next.type ||
        previous.offset != next.offset || previous.size != next.size || previous.fragment != next.fragment))
      conflict = true;
    previous = next;
  };
  for (Instruction &instruction : instructions(function)) {
    if (auto *value = dyn_cast<DbgValueInst>(&instruction))
      if (value->getNumVariableLocationOps() == 1)
        observe(value->getVariable(), value->getExpression(), value->getValue());
    for (DPValue &value : instruction.getDbgValueRange())
      if (value.isDbgValue() && value.getNumVariableLocationOps() == 1)
        observe(value.getVariable(), value.getExpression(), value.getVariableLocationOp(0));
  }
  if (conflict || !fragmented) return false;
  if (llvm::any_of(bindings, [](const Binding &b) { return !b.variable; })) {
    // An optimized-away ordinary formal can retain only an undef/poison
    // debug binding. Recover its slot only in a complete source-ordered ABI,
    // anchored by every surviving whole/fragment binding, with no executable
    // use and an exact physical/source type match. No pointer is retyped.
    unsigned cursor = 0;
    for (unsigned sourceIndex = 1; sourceIndex < signature.size(); ++sourceIndex) {
      SmallVector<unsigned, 4> positions;
      for (unsigned i = 0; i < bindings.size(); ++i)
        if (bindings[i].variable && bindings[i].variable->getArg() == sourceIndex)
          positions.push_back(i);
      if (!positions.empty()) {
        for (unsigned position : positions) if (position != cursor++) return false;
        continue;
      }
      auto *variable = eliminated[sourceIndex];
      if (!variable || cursor == bindings.size() || bindings[cursor].variable ||
          !function.getArg(cursor)->use_empty() ||
          !parameterTypeMatches(variable->getType(), function.getArg(cursor)->getType(), layout))
        return false;
      auto &binding = bindings[cursor++];
      binding.variable = variable; binding.type = variable->getType();
      binding.size = layout.getTypeSizeInBits(function.getArg(cursor - 1)->getType());
    }
    if (cursor != bindings.size()) return false;
  }
  // Every source input is represented completely once; reject aliases,
  // overlapping fragments and partial source-record promotions.
  for (unsigned i = 1; i < signature.size(); ++i) {
    SmallVector<const Binding *, 4> parts;
    for (const Binding &binding : bindings) if (binding.variable->getArg() == i) parts.push_back(&binding);
    if (parts.empty()) return false;
    if (parts.size() == 1 && !parts[0]->fragment) continue;
    auto *source = dyn_cast_or_null<DIType>(signature[i]);
    SmallPtrSet<DIType *, 8> seen;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
      unsigned tag = derived->getTag();
      if (!seen.insert(source).second || !derived->getAnnotations().empty() ||
          (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
           tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type)) return false;
      source = derived->getBaseType();
    }
    auto *record = dyn_cast_or_null<DICompositeType>(source);
    if (!record || (record->getTag() != dwarf::DW_TAG_structure_type &&
        record->getTag() != dwarf::DW_TAG_class_type)) return false;
    llvm::sort(parts, [](const Binding *a, const Binding *b) { return a->offset < b->offset; });
    uint64_t end = 0;
    for (const Binding *part : parts) {
      if (part->offset != end) return false;
      end += part->size;
    }
    if (end != record->getSizeInBits()) return false;
  }
  return true;
}
inline bool normalizeFragmentParameters(llvm::Function &function) {
  using namespace llvm;
  SmallVector<FragmentParameterBinding, 8> bindings;
  if (!fragmentParameterBindings(function, bindings)) return false;
  auto *scope = function.getSubprogram();
  auto signature = scope->getType()->getTypeArray();
  if (!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi", MDNode::get(function.getContext(), {scope->getType()}));
  auto *revised = MDNode::replaceWithDistinct(scope->clone());
  ebpfos::rebaseDebugSubprogram(function, revised); scope = revised;
  DIBuilder debug(*function.getParent(), true);
  DenseMap<DILocalVariable *, DILocalVariable *> locals;
  auto local = [&](DILocalVariable *variable) {
    if (variable->getScope() != scope || !variable->getArg()) return variable;
    auto [found, inserted] = locals.try_emplace(variable, nullptr);
    if (inserted) found->second = DILocalVariable::get(function.getContext(), scope,
        variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
        0, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
    return found->second;
  };
  SmallVector<Metadata *, 8> retained, types{signature[0]};
  for (DINode *node : scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? local(cast<DILocalVariable>(node)) : node);
  for (Instruction &instruction : instructions(function)) {
    if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(local(value->getVariable()));
    for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(local(value.getVariable()));
  }
  for (unsigned i = 0; i < bindings.size(); ++i) {
    types.push_back(bindings[i].type);
    retained.push_back(debug.createParameterVariable(scope, "ebpfos_field_arg" + std::to_string(i + 1),
        i + 1, scope->getFile(), scope->getLine(), bindings[i].type, false, DINode::FlagArtificial));
  }
  scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  debug.finalize();
  errs() << "fragment_value_abi " << function.getName() << " arguments=" << bindings.size() << '\n';
  return true;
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
  SmallVector<unsigned, 4> changed, records;
  for (unsigned i = 0; i < original.size(); ++i) {
    auto *physical = i ? function.getArg(i - 1)->getType() : function.getReturnType();
    auto *source = dyn_cast_or_null<DIType>(original[i]);
    auto *leaf = integerWrapperValue(source, physical, module.getDataLayout());
    types.push_back(leaf ? leaf : source);
    if (leaf) changed.push_back(i);
    else if (auto *integer = dyn_cast<IntegerType>(physical);
        integer && completeIntegerRecord(source, integer->getBitWidth())) {
      records.push_back(i); changed.push_back(i);
    }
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
  for (unsigned index : records) {
    auto *physical = index ? function.getArg(index - 1)->getType() : function.getReturnType();
    types[index] = debug.createBasicType("__ebpfos_record_bits",
        cast<IntegerType>(physical)->getBitWidth(), dwarf::DW_ATE_unsigned);
  }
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
