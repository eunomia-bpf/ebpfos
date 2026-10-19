// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_result_layout.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include <array>
#include <map>
namespace ebpfos::native_set {
using namespace llvm;
static inline bool scalarResultArgumentPointer(DIType *source, Type *physical, const DataLayout &layout) {
  std::set<DIType *> seen;
  while (auto *type = dyn_cast_or_null<DIDerivedType>(source)) {
    if (!seen.insert(source).second || !type->getAnnotations().empty()) return false;
    if (type->getTag() == dwarf::DW_TAG_pointer_type)
      return physical->isPointerTy() && !physical->getPointerAddressSpace() &&
          type->getSizeInBits() == layout.getPointerSizeInBits();
    if (!type->getAnnotations().empty() ||
        (type->getTag() != dwarf::DW_TAG_typedef && type->getTag() != dwarf::DW_TAG_const_type &&
         type->getTag() != dwarf::DW_TAG_volatile_type)) return false;
    source = type->getBaseType();
  }
  return false;
}
// Clang can materialize a by-value record from separate integer formals.
// Debug scope identifies the source parameter; actual entry stores establish
// its complete representation. No omitted word or pointer is reconstructed.
static inline bool scalarResultArgumentDescriptions(Function &body, DITypeRefArray signature,
    SmallVectorImpl<DILocalVariable *> &variables,
    SmallVectorImpl<DIType *> &descriptions, SmallVectorImpl<unsigned> &origins,
    std::set<unsigned> &split) {
  auto *scope = body.getSubprogram();
  auto &layout = body.getParent()->getDataLayout();
  SmallVector<bool, 8> logical(signature.size(), false);
  auto assign = [&](Argument *argument, DILocalVariable *variable, DIType *type) {
    unsigned index = argument->getArgNo();
    if (variables[index] && (origins[index] != variable->getArg() - 1 ||
        descriptions[index] != type || variables[index]->getName() != variable->getName() ||
        variables[index]->getAnnotations().get() != variable->getAnnotations().get())) return false;
    variables[index] = variable; descriptions[index] = type;
    origins[index] = variable->getArg() - 1;
    logical[variable->getArg()] = true;
    return true;
  };
  std::map<unsigned, std::pair<DILocalVariable *, std::array<Argument *,2>>> fragments;
  for (Instruction &instruction : instructions(body)) {
    if (auto *value = dyn_cast<DbgValueInst>(&instruction); value && !isa<DbgAssignIntrinsic>(value)) {
      auto *variable = value->getVariable();
      auto *argument = value->getNumVariableLocationOps() == 1 ?
          dyn_cast<Argument>(value->getValue()) : nullptr;
      if (!argument || argument->getParent() != &body || variable->getScope() != scope ||
          !variable->getArg() || variable->getArg() >= signature.size()) continue;
      auto *type = dyn_cast_or_null<DIType>(signature[variable->getArg()]);
      if (variable->getType() != type) return false;
      auto expression = value->getExpression()->getElements();
      if (!expression.empty()) {
        auto *pair = StructType::get(body.getContext(), {Type::getInt64Ty(body.getContext()),
                                                       Type::getInt64Ty(body.getContext())});
        auto *record = scalarResultRecord(type, pair, layout);
        if (!record || !argument->getType()->isIntegerTy(64) || expression.size()!=3 ||
            expression[0]!=dwarf::DW_OP_LLVM_fragment || expression[2]!=64 ||
            (expression[1]!=0 && expression[1]!=64)) return false;
        auto &binding = fragments[variable->getArg()];
        unsigned word=expression[1]/64;
        if ((binding.first && binding.first!=variable) ||
            (binding.second[word] && binding.second[word]!=argument)) return false;
        binding.first=variable;binding.second[word]=argument;
        continue;
      }
      if (!scalarResultArgumentPointer(type, argument->getType(), layout) &&
          !scalarResultInteger(type, argument->getType())) continue;
      if (!assign(argument, variable, type)) return false;
    }
    DILocalVariable *variable = nullptr; Value *address = nullptr;
    if (auto *declare = dyn_cast<DbgDeclareInst>(&instruction)) {
      if (declare->getExpression()->getNumElements()) continue;
      variable = declare->getVariable(); address = declare->getAddress();
    } else if (auto *assignment = dyn_cast<DbgAssignIntrinsic>(&instruction)) {
      if (assignment->getExpression()->getNumElements() ||
          assignment->getAddressExpression()->getNumElements()) continue;
      variable = assignment->getVariable(); address = assignment->getAddress();
    } else continue;
    auto *allocation = dyn_cast<AllocaInst>(address);
    if (!allocation || allocation->getParent() != &body.getEntryBlock() ||
        variable->getScope() != scope || !variable->getArg() ||
        variable->getArg() >= signature.size() ||
        !variable->getAnnotations().empty() || variable->getName().ends_with("__sz") ||
        variable->getName().ends_with("__szk") || allocation->isArrayAllocation()) continue;
    auto *type = dyn_cast_or_null<DIType>(signature[variable->getArg()]);
    auto *record = variable->getType() == type ?
        scalarResultRecord(type, allocation->getAllocatedType(), layout) : nullptr;
    if (!record) continue;
    if (split.count(variable->getArg() - 1)) return false;
    StoreInst *stores[2] = {}; Argument *words[2] = {};
    for (Instruction &entry : body.getEntryBlock()) {
      auto *store = dyn_cast<StoreInst>(&entry);
      if (!store || store->isVolatile() || store->isAtomic()) continue;
      int64_t offset = 0;
      if (GetPointerBaseWithConstantOffset(store->getPointerOperand(), offset, layout) != allocation ||
          (offset != 0 && offset != 8)) continue;
      unsigned field = offset / 8;
      if (stores[field]) continue;
      auto *argument = dyn_cast<Argument>(store->getValueOperand());
      if (!argument || argument->getParent() != &body || !argument->getType()->isIntegerTy(64)) return false;
      stores[field] = store; words[field] = argument;
    }
    if (!stores[0] || !stores[1] || words[0]->getArgNo() + 1 != words[1]->getArgNo()) return false;
    // Entry initialization must precede every observation of the record.
    SmallVector<Value *, 8> pending{allocation}; SmallPtrSet<Value *, 16> seen;
    while (!pending.empty()) {
      auto *value = pending.pop_back_val(); if (!seen.insert(value).second) continue;
      for (User *user : value->users()) {
        if (isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)) {
          pending.push_back(cast<Value>(user)); continue;
        }
        auto *use = dyn_cast<Instruction>(user); if (!use) return false;
        if (isa<DbgInfoIntrinsic>(use) || use == stores[0] || use == stores[1]) continue;
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(use); intrinsic && intrinsic->isLifetimeStartOrEnd()) continue;
        if (use->getParent() == &body.getEntryBlock() &&
            (!stores[0]->comesBefore(use) || !stores[1]->comesBefore(use))) return false;
      }
    }
    for (unsigned field = 0; field < 2; ++field) {
      auto *member = cast<DIDerivedType>(record->getElements()[field]);
      if (!assign(words[field], variable, member->getBaseType())) return false;
    }
    split.insert(variable->getArg() - 1);
  }
  for (auto &[index,binding]:fragments) {
    auto *low=binding.second[0],*high=binding.second[1];
    if (!low || !high || low->getArgNo()+1!=high->getArgNo() || split.count(index-1)) return false;
    auto *record=cast<DICompositeType>(scalarResultUnqualified(binding.first->getType()));
    for (unsigned word=0;word<2;++word)
      if (!assign(binding.second[word],binding.first,
          cast<DIDerivedType>(record->getElements()[word])->getBaseType())) return false;
    split.insert(index-1);
  }
  for (unsigned i = 1; i < logical.size(); ++i) if (!logical[i]) return false;
  for (auto *variable : variables) if (!variable) return false;
  for (unsigned i = 1; i < origins.size(); ++i) if (origins[i] < origins[i - 1]) return false;
  return true;
}
} // namespace ebpfos::native_set
