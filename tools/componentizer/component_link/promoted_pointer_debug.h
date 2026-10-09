// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "unit_types.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"

namespace component_link {
// Recover an actual promoted pointer value from caller debug bindings and
// exact source field loads. This describes an existing SSA argument; it adds
// neither executable operations nor pointer authority. Unknown/escaping calls,
// ambiguous objects, unions and padding never supply a source description.
class PointerSourceDescriptions {
  llvm::Module &module;
  llvm::DenseMap<llvm::Function *, llvm::DenseMap<llvm::Value *, llvm::DIType *>> objects;
  static llvm::DIType *unqualified(llvm::DIType *type) {
    using namespace llvm;
    SmallPtrSet<DIType *, 8> seen;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      unsigned tag = derived->getTag();
      if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
          tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
      if (!seen.insert(type).second || !derived->getAnnotations().empty()) return nullptr;
      type = derived->getBaseType();
    }
    return type;
  }
  static bool same(llvm::DIType *left, llvm::DIType *right) {
    std::set<std::pair<llvm::DIType *, llvm::DIType *>> seen;
    return sameSourceType(left, right, seen);
  }
  llvm::DenseMap<llvm::Value *, llvm::DIType *> &bindings(llvm::Function &function) {
    using namespace llvm;
    auto [found, inserted] = objects.try_emplace(&function);
    if (!inserted) return found->second;
    auto &result = found->second;
    auto assignedBase = [](DIExpression *expression) {
      auto elements = expression->getElements();
      return elements.empty() || (elements.size() == 3 &&
          elements[0] == dwarf::DW_OP_LLVM_fragment && elements[1] == 0);
    };
    auto bind = [&](Value *value, DILocalVariable *variable, DIExpression *expression, bool address) {
      if (!value || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          expression->getNumElements() || !variable->getAnnotations().empty() ||
          variable->getScope()->getSubprogram() != function.getSubprogram()) return;
      DIType *type = variable->getType();
      int64_t offset = 0;
      Value *base = GetPointerBaseWithConstantOffset(value, offset, module.getDataLayout());
      if (offset) return;
      if (address) {
        auto *allocation = dyn_cast<AllocaInst>(base);
        auto *count = allocation ? dyn_cast<ConstantInt>(allocation->getArraySize()) : nullptr;
        if (!allocation || !count || !count->isOne() || !allocation->getAllocatedType()->isSized()) return;
        auto size = module.getDataLayout().getTypeAllocSize(allocation->getAllocatedType());
        type = unqualified(type);
        if (size.isScalable() || !type || type->getSizeInBits() != size.getFixedValue() * 8) return;
      } else {
        // A whole identified formal has its actual C pointer type. Do not use
        // a stale prototype array alone when its debug value has disappeared.
        auto *argument = dyn_cast<Argument>(base);
        auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(type));
        if (!argument || argument->getParent() != &function || !variable->getArg() ||
            !pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type ||
            pointer->getSizeInBits() != 64 || !pointer->getAnnotations().empty()) return;
        type = unqualified(pointer->getBaseType());
      }
      if (!type) return;
      auto [previous, fresh] = result.try_emplace(base, type);
      if (!fresh && (!previous->second || !same(previous->second, type))) previous->second = nullptr;
    };
    for (Instruction &instruction : instructions(function)) {
      if (auto *value = dyn_cast<DbgDeclareInst>(&instruction))
        bind(value->getAddress(), value->getVariable(), value->getExpression(), true);
      else if (auto *value = dyn_cast<DbgAssignIntrinsic>(&instruction)) {
        if (assignedBase(value->getExpression()))
          bind(value->getAddress(), value->getVariable(), value->getAddressExpression(), true);
      } else if (auto *value = dyn_cast<DbgValueInst>(&instruction))
        if (value->getNumVariableLocationOps() == 1)
          bind(value->getValue(), value->getVariable(), value->getExpression(), false);
      for (DPValue &value : instruction.getDbgValueRange()) {
        if (value.isDbgAssign()) {
          if (assignedBase(value.getExpression()))
            bind(value.getAddress(), value.getVariable(), value.getAddressExpression(), true);
        }
        else if (value.getNumVariableLocationOps() == 1)
          bind(value.getVariableLocationOp(0), value.getVariable(), value.getExpression(), value.isDbgDeclare());
      }
    }
    return result;
  }
  static llvm::DIType *pointerField(llvm::DIType *type, uint64_t offset,
                                    llvm::SmallPtrSetImpl<llvm::DIType *> &seen) {
    using namespace llvm;
    DIType *original = type;
    type = unqualified(type);
    if (!type || !seen.insert(type).second) return nullptr;
    if (auto *pointer = dyn_cast<DIDerivedType>(type))
      return pointer->getTag() == dwarf::DW_TAG_pointer_type && !offset &&
          pointer->getSizeInBits() == 64 && pointer->getAnnotations().empty() ? original : nullptr;
    auto *record = dyn_cast<DICompositeType>(type);
    if (!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
        offset > record->getSizeInBits() || 64 > record->getSizeInBits() - offset) return nullptr;
    if (record->getTag() == dwarf::DW_TAG_array_type) {
      auto *element = record->getBaseType();
      auto *physical = unqualified(element);
      uint64_t bits = physical ? physical->getSizeInBits() : 0;
      return bits && offset % bits + 64 <= bits ? pointerField(element, offset % bits, seen) : nullptr;
    }
    if (record->getTag() != dwarf::DW_TAG_structure_type && record->getTag() != dwarf::DW_TAG_class_type)
      return nullptr;
    DIDerivedType *selected = nullptr;
    for (DINode *node : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(node);
      if (!member || member->getTag() != dwarf::DW_TAG_member) continue;
      uint64_t start = member->getOffsetInBits(), bits = member->getSizeInBits();
      if (offset < start || offset - start > bits || 64 > bits - (offset - start)) continue;
      if (selected || member->isBitField() || !member->getAnnotations().empty()) return nullptr;
      selected = member;
    }
    return selected ? pointerField(selected->getBaseType(), offset - selected->getOffsetInBits(), seen) : nullptr;
  }
  llvm::DIType *loadedType(llvm::Value *value) {
    using namespace llvm;
    auto *load = dyn_cast<LoadInst>(value);
    if (!load || !load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace()) return nullptr;
    int64_t offset = 0;
    Value *base = GetPointerBaseWithConstantOffset(load->getPointerOperand(), offset, module.getDataLayout());
    if (offset < 0 || uint64_t(offset) > UINT64_MAX / 8) return nullptr;
    auto &source = bindings(*load->getFunction());
    auto found = source.find(base);
    if (found == source.end() || !found->second) return nullptr;
    SmallPtrSet<DIType *, 8> seen;
    return pointerField(found->second, uint64_t(offset) * 8, seen);
  }
public:
  explicit PointerSourceDescriptions(llvm::Module &source) : module(source) {}
  llvm::DIType *incoming(llvm::Argument &argument) {
    using namespace llvm;
    auto *function = argument.getParent();
    if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        module.getDataLayout().getPointerSizeInBits(0) != 64 ||
        module.getDataLayout().isNonIntegralAddressSpace(0)) return nullptr;
    DIType *type = nullptr;
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledOperand() != function ||
          call->getFunctionType() != function->getFunctionType()) return nullptr;
      Value *value = call->getArgOperand(argument.getArgNo());
      if (isa<ConstantPointerNull>(value)) continue;
      auto *next = loadedType(value);
      if (!next || (type && !same(type, next))) return nullptr;
      type = next;
    }
    return type;
  }
};
} // namespace component_link
