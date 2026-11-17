// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "promoted_pointer_debug.h"
#include "../abi/native_constant_formals.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/TargetParser/Triple.h"

namespace component_link {
inline constexpr char AddressResultBitsName[] = "__ebpfos_address_result";
// Parameter annotations can live only in debug intrinsics/records. Retain
// those same variables before inspecting or composing a callable contract.
inline bool retainSourceParameters(llvm::Function &function) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (!scope) return false;
  SmallVector<Metadata *> retained;
  for (DINode *node : scope->getRetainedNodes()) retained.push_back(node);
  bool changed = false;
  auto retain = [&](DILocalVariable *variable) {
    if (!variable || variable->getScope() != scope || !variable->getArg() ||
        variable->getName().empty() || llvm::is_contained(retained, variable)) return;
    retained.push_back(variable);
    changed = true;
  };
  for (Instruction &instruction : instructions(function)) {
    if (auto *intrinsic = dyn_cast<DbgVariableIntrinsic>(&instruction))
      retain(intrinsic->getVariable());
    for (DPValue &value : instruction.getDbgValueRange()) retain(value.getVariable());
  }
  if (changed)
    scope->replaceRetainedNodes(MDTuple::get(function.getContext(), retained));
  return changed;
}
inline bool parameterTypeMatches(llvm::DIType *type, llvm::Type *valueType,
                                 const llvm::DataLayout &layout) {
  using namespace llvm;
  auto *physical = type;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(physical)) {
    unsigned tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
    physical = derived->getBaseType();
  }
  // C bool has one logical SSA bit but occupies one byte in its source
  // debug/BTF type. Retain that type when projecting a callable signature.
  if (auto *boolean = dyn_cast_or_null<DIBasicType>(physical))
    if (valueType->isIntegerTy(1) && boolean->getEncoding() == dwarf::DW_ATE_boolean &&
        boolean->getSizeInBits() == layout.getTypeStoreSize(valueType) * 8)
      return true;
  return physical && (valueType->isIntegerTy() || valueType->isPointerTy()) &&
      physical->getSizeInBits() == layout.getTypeSizeInBits(valueType) &&
      (valueType->isPointerTy() == (physical->getTag() == dwarf::DW_TAG_pointer_type));
}
// DAE and argument promotion change private callables without updating their
// source prototypes. Retain whole-value source descriptions where available.
// A promoted integer with no source parameter identity has its exact LLVM bit
// type; it conveys no native enum identity or pointer authority. Public
// callables may opt in to the same projection after extraction removes their
// private linkage. Pointer inputs still need a whole source description.
inline bool normalizePrivateParameters(llvm::Function &function,
                                       PointerSourceDescriptions *pointers = nullptr,
                                       bool allowPublicWholeValues = false) {
  using namespace llvm;
  ebpfos::retainNativeConstantFormals(function);
  auto *scope = function.getSubprogram();
  bool privateCallable = function.hasLocalLinkage() || (scope && scope->isLocalToUnit());
  if (!scope || !scope->getType() || function.isDeclaration() ||
      (!privateCallable && !allowPublicWholeValues) ||
      function.isVarArg()) return false;
  auto signature = scope->getType()->getTypeArray();
  if (!signature.size()) return false;
  SmallVector<DILocalVariable *> parameters(function.arg_size(), nullptr);
  SmallVector<DILocalVariable *> localPointers(function.arg_size(), nullptr);
  SmallVector<unsigned char> localConflicts(function.arg_size(), 0);
  DenseMap<DILocalVariable *, Argument *> identities;
  bool conflict = false;
  bool entryPrefix = true;
  auto observe = [&](DILocalVariable *variable, DIExpression *expression, Value *value) {
    auto *argument = dyn_cast_or_null<Argument>(value);
    // Clang's unsigned i1-to-byte description is the same whole bool value;
    // fragments, signed conversions and other expressions remain unresolved.
    const uint64_t boolean[] = {dwarf::DW_OP_LLVM_convert, 1, dwarf::DW_ATE_unsigned,
        dwarf::DW_OP_LLVM_convert, 8, dwarf::DW_ATE_unsigned, dwarf::DW_OP_stack_value};
    bool boolValue = argument && argument->getType()->isIntegerTy(1) &&
        expression->getElements() == ArrayRef<uint64_t>(boolean);
    // IPO can replace a source record argument with its fields. A pointer
    // field may survive only as an entry-local debug value, while the original
    // formal is undef. Retain that exact pointee type without making the local
    // variable a source formal or transferring its annotations to another slot.
    bool localPointer = argument && argument->getType()->isPointerTy() && entryPrefix;
    if (!argument || argument->getParent() != &function || (!variable->getArg() && !localPointer) ||
        variable->getScope() != scope || (expression->getNumElements() && !boolValue)) return;
    if (!variable->getArg()) {
      auto index = argument->getArgNo();
      auto *&previous = localPointers[index];
      if (previous && previous->getType() != variable->getType()) localConflicts[index] = 1;
      if (!previous) previous = variable;
      return;
    }
    auto [found, inserted] = identities.try_emplace(variable, argument);
    if (!inserted && found->second != argument) conflict = true;
    auto *&previous = parameters[argument->getArgNo()];
    if (previous && previous->getType() != variable->getType()) conflict = true;
    if (!previous) previous = variable;
  };
  for (Instruction &instruction : instructions(function)) {
    entryPrefix &= instruction.getParent() == &function.getEntryBlock();
    if (auto *value = dyn_cast<DbgValueInst>(&instruction))
      if (value->getNumVariableLocationOps() == 1)
        observe(value->getVariable(), value->getExpression(), value->getValue());
    for (DPValue &value : instruction.getDbgValueRange())
      if (value.isDbgValue() && value.getNumVariableLocationOps() == 1)
        observe(value.getVariable(), value.getExpression(), value.getVariableLocationOp(0));
    if (!isa<DbgInfoIntrinsic>(instruction)) entryPrefix = false;
  }
  // Source formals retain their own roles and descriptions regardless of
  // local aliases or debug record order. Local evidence fills only IPO's
  // otherwise undescribed pointer fields.
  for (unsigned index = 0; index < parameters.size(); ++index)
    if (!parameters[index]) {
      if (localConflicts[index]) conflict = true;
      parameters[index] = localPointers[index];
    }
  if (conflict) return false;
  auto matches = [&](DIType *type, Type *valueType) {
    return parameterTypeMatches(type, valueType, function.getParent()->getDataLayout());
  };
  // Leave already consistent source signatures, including enums and unused
  // inputs, untouched. Equal arity alone is insufficient: argument promotion
  // can replace a record pointer with a scalar field in the same slot.
  if (signature.size() == function.arg_size() + 1) {
    bool consistent = true;
    for (Argument &argument : function.args())
      consistent &= matches(signature[argument.getArgNo() + 1], argument.getType());
    if (consistent) return false;
  }
  DIType *result = function.getReturnType()->isVoidTy() ? nullptr : signature[0];
  // Return packing also uses this before replacing an aggregate result with
  // storage. Retain its existing record description when its physical size
  // still agrees; never construct a new native record from the LLVM shape.
  auto *record = dyn_cast_or_null<DICompositeType>(result);
  bool aggregateResult = function.getReturnType()->isStructTy() && record &&
      (record->getTag() == dwarf::DW_TAG_structure_type ||
       record->getTag() == dwarf::DW_TAG_class_type) &&
      record->getSizeInBits() == function.getParent()->getDataLayout().getTypeSizeInBits(function.getReturnType());
  // The BPF global result ABI already describes an integral pointer as
  // scalar address bits. Preserve that result while projecting parameters;
  // it grants no pointer contract or native callable identity.
  auto *pointerResult = dyn_cast<PointerType>(function.getReturnType());
  auto *addressBits = dyn_cast_or_null<DIBasicType>(result);
  const auto &layout = function.getParent()->getDataLayout();
  bool addressResult = Triple(function.getParent()->getTargetTriple()).isBPF() &&
      pointerResult && !pointerResult->getAddressSpace() &&
      !layout.isNonIntegralPointerType(pointerResult) && layout.getPointerSizeInBits(0) == 64 &&
      addressBits && addressBits->getName() == AddressResultBitsName &&
      addressBits->getSizeInBits() == 64 && addressBits->getEncoding() == dwarf::DW_ATE_unsigned;
  if (!function.getReturnType()->isVoidTy() &&
      !matches(result, function.getReturnType()) && !aggregateResult && !addressResult) return false;
  SmallVector<Metadata *> types{result};
  SmallVector<unsigned> promoted;
  SmallVector<unsigned> promotedPointers;
  // The source C prototype omits LLVM's hidden result-storage pointer. Its
  // sret attribute supplies the physical slot; the retained source result
  // supplies its actual pointee, including after the void-result projection.
  DIType *hiddenResult = signature[0];
  if (!hiddenResult)
    if (auto *saved = function.getMetadata("ebpfos.source.value-abi"))
      if (saved->getNumOperands() == 1)
        if (auto *logical = dyn_cast<DISubroutineType>(saved->getOperand(0)))
          if (logical->getTypeArray().size()) hiddenResult = logical->getTypeArray()[0];
  SmallVector<unsigned> hiddenResults;
  for (Argument &argument : function.args()) {
    auto *variable = parameters[argument.getArgNo()];
    auto *type = variable ? variable->getType() : nullptr;
    if (!variable && argument.hasStructRetAttr() && hiddenResult) {
      auto *storage = argument.getParamStructRetType();
      DIType *source = hiddenResult;
      while (auto *alias = dyn_cast_or_null<DIDerivedType>(source)) source = alias->getBaseType();
      auto *record = dyn_cast_or_null<DICompositeType>(source);
      const auto &layout = function.getParent()->getDataLayout();
      if (argument.getType()->isPointerTy() && function.getReturnType()->isVoidTy() &&
          record && storage && storage->isSized() &&
          record->getSizeInBits() == layout.getTypeAllocSizeInBits(storage)) {
        hiddenResults.push_back(argument.getArgNo());
        promotedPointers.push_back(argument.getArgNo());
        types.push_back(nullptr);
        continue;
      }
    }
    if (variable && !matches(type, argument.getType())) return false;
    if (!variable) {
      auto *integer = dyn_cast<IntegerType>(argument.getType());
      if (integer && integer->getBitWidth() <= 64) promoted.push_back(argument.getArgNo());
      else if (pointers && (type = pointers->incoming(argument)))
        promotedPointers.push_back(argument.getArgNo());
      else return false;
    }
    if (variable && !variable->getArg())
      promotedPointers.push_back(argument.getArgNo());
    types.push_back(type);
  }
  // Every pointer still requires an identified, matching source description:
  // either its whole debug value or exact field loads at every real caller.
  // Only after the complete projection succeeds create physical scalar types.
  DIBuilder debug(*function.getParent(), true);
  if (!function.getMetadata("ebpfos.source.value-abi"))
    function.setMetadata("ebpfos.source.value-abi",
        MDNode::get(function.getContext(), {scope->getType()}));
  for (unsigned index : promoted) {
    unsigned bits = function.getArg(index)->getType()->getIntegerBitWidth();
    types[index + 1] = debug.createBasicType("__ebpfos_bits" + std::to_string(bits),
        bits == 1 ? 8 : bits, bits == 1 ? dwarf::DW_ATE_boolean : dwarf::DW_ATE_unsigned);
  }
  for (unsigned index : hiddenResults)
    types[index + 1] = debug.createPointerType(hiddenResult,
        function.getParent()->getDataLayout().getPointerSizeInBits(
            function.getArg(index)->getType()->getPointerAddressSpace()));
  DenseMap<DILocalVariable *, DILocalVariable *> variables;
  auto remap = [&](DILocalVariable *variable) {
    if (!variable || variable->getScope() != scope || !variable->getArg()) return variable;
    if (auto found = variables.find(variable); found != variables.end()) return found->second;
    unsigned index = 0;
    for (unsigned i = 0; i < parameters.size(); ++i)
      if (parameters[i] == variable) index = i + 1;
    // A removed input is still a source variable, but no longer an ABI formal.
    auto *updated = DILocalVariable::get(function.getContext(), scope,
        variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
        index, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
    variables[variable] = updated;
    return updated;
  };
  SmallVector<Metadata *> retained;
  for (DINode *node : scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
  SmallVector<unsigned> generated(promoted.begin(), promoted.end());
  generated.append(promotedPointers);
  for (unsigned index : generated)
    retained.push_back(debug.createParameterVariable(scope, "arg" + std::to_string(index),
        index + 1, scope->getFile(), scope->getLine(), cast<DIType>(types[index + 1]), false));
  for (Instruction &instruction : instructions(function)) {
    if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction))
      value->setVariable(remap(value->getVariable()));
    for (DPValue &value : instruction.getDbgValueRange())
      value.setVariable(remap(value.getVariable()));
  }
  scope->replaceRetainedNodes(MDTuple::get(function.getContext(), retained));
  scope->replaceType(DISubroutineType::get(function.getContext(),
      scope->getType()->getFlags(), scope->getType()->getCC(),
      MDTuple::get(function.getContext(), types)));
  debug.finalize();
  if (!promotedPointers.empty())
    errs() << "promoted_pointer_abi " << function.getName() << " pointers=" << promotedPointers.size() << '\n';
  return true;
}
} // namespace component_link
