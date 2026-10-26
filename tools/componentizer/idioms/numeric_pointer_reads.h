// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_address_uses.h"
#include "pointer_representation_stores.h"
#include "readonly_source_types.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// The compiled global ABI returns integral pointer representations as scalar
// words and retains the logical source prototype for linking. A returned load
// therefore observes address bits; it supplies no reference or memory authority.
// Keep annotated or unidentified result contracts outside this analysis. The
// function-only protocol-loop tag describes progress, not the result value.
inline bool ordinaryAddressResultAnnotations(const llvm::DISubprogram &scope) {
  using namespace llvm;
  if (scope.getAnnotations().empty()) return true;
  for (const MDOperand &entry : scope.getAnnotations()->operands()) {
    auto *tuple = dyn_cast_or_null<MDNode>(entry.get());
    if (!tuple || tuple->getNumOperands() != 2) return false;
    auto *kind = dyn_cast_or_null<MDString>(tuple->getOperand(0));
    auto *value = dyn_cast_or_null<MDString>(tuple->getOperand(1));
    if (!kind || !value || kind->getString() != "btf_decl_tag" ||
        value->getString() != "loop:kernel_protocol") return false;
  }
  return true;
}
inline bool addressRepresentationResult(const llvm::Function &function) {
  using namespace llvm;
  auto *result = dyn_cast<PointerType>(function.getReturnType());
  const auto &layout = function.getParent()->getDataLayout();
  auto *scope = function.getSubprogram();
  if (!result || result->getAddressSpace() || layout.isNonIntegralPointerType(result) ||
      layout.getPointerSizeInBits(0) != 64 || !scope || !ordinaryAddressResultAnnotations(*scope)) return false;
  auto *signature = scope->getType();
  if (auto *original = function.getMetadata("ebpfos.source.value-abi"))
    if (original->getNumOperands() == 1)
      signature = dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
  if (!signature || !signature->getTypeArray().size()) return false;
  auto *type = dyn_cast_or_null<DIType>(signature->getTypeArray()[0]);
  SmallPtrSet<DIType *, 8> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty()) return false;
    unsigned tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
    type = derived->getBaseType();
  }
  auto *pointer = dyn_cast_or_null<DIDerivedType>(type);
  if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits() != 64 || pointer->getDWARFAddressSpace() ||
      !pointer->getAnnotations().empty()) return false;
  // A loaded callback result is also an address representation in the scalar
  // result ABI. Its logical signature remains available for linking; this
  // supplies neither a callable target nor a memory capability. The closed
  // read graph still rejects invocation and unknown escapes of loaded values.
  type = pointer->getBaseType(); seen.clear();
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty()) return false;
    unsigned tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
    type = derived->getBaseType();
  }
  return isa_and_nonnull<DISubroutineType>(type) ||
      readonlySourcePointee(pointer->getBaseType());
}
// Reading an address representation does not acquire a reference or a pointer
// capability. Follow comparisons, offsets and explicit integer observations.
// Complete mutable output slots can observe loaded
// address representations; no dereference or unknown escape. Loaded bits can
// return through the existing scalar result ABI, with source contracts retained.
static inline bool numericPointerRead(llvm::Value &root) {
  using namespace llvm;
  if (!root.getType()->isPointerTy() || root.getType()->getPointerAddressSpace()) return false;
  SmallVector<Value *, 8> pending{&root};
  SmallPtrSet<Value *, 16> seen;
  while (!pending.empty()) {
    auto *value = pending.pop_back_val();
    if (!seen.insert(value).second) continue;
    for (User *user : value->users()) {
      if (isa<DbgVariableIntrinsic>(user)) continue;
      if (auto *ret = dyn_cast<ReturnInst>(user); ret && isa<LoadInst>(root) &&
          ret->getReturnValue() == value && addressRepresentationResult(*ret->getFunction())) continue;
      if (auto *integer = dyn_cast<PtrToIntInst>(user)) {
        if (integer->getPointerOperand() != value || !numericAddressUses(*integer)) return false;
        continue;
      }
      if (auto *compare = dyn_cast<ICmpInst>(user)) {
        continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getValueOperand()!=value || !pointerRepresentationStore(*store))return false;
        continue;
      }
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace())return false;
        pending.push_back(gep);continue;
      }
      // A pointer choice keeps representation bits. Close every outgoing
      // use of the joined value; a dereference or escape in any arm still
      // refuses this numeric view. Store proofs separately check all origins.
      if (isa<PHINode>(user) || isa<SelectInst>(user)) {
        auto *choice=cast<Instruction>(user);
        if(!choice->getType()->isPointerTy() || choice->getType()->getPointerAddressSpace())return false;
        pending.push_back(choice);continue;
      }
      if (auto *cast = dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace()) return false;
        pending.push_back(cast);
        continue;
      }
      return false;
    }
  }
  return true;
}
// A stored view must originate solely in non-atomic address-representation
// loads. The existing read lowering returns those bits as scalar integers.
// Derived addresses retain their original arithmetic and comparisons, without
// acquiring a pointer capability. Actual incoming pointers remain excluded.
template<class LoadedUse>
inline bool loadedPointerRepresentation(llvm::Value &root,LoadedUse loadedUse) {
  using namespace llvm;
  SmallVector<Value *,8> pending{&root};SmallPtrSet<Value *,16> seen;
  bool loaded=false;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
    if(auto *load=dyn_cast<LoadInst>(value)) {
      if(load->isAtomic() || !loadedUse(*load))return false;
      loaded=true;continue;
    }
    if(isa<ConstantPointerNull>(value))continue;
    // Every arm must be a closed loaded representation or NULL. Loops may
    // revisit a joined value, but at least one real load remains required;
    // incoming capabilities and fabricated addresses cannot become a copied
    // load by meeting another arm here.
    if(auto *join=dyn_cast<PHINode>(value)) {
      for(Value *incoming:join->incoming_values())pending.push_back(incoming);
      continue;
    }
    if(auto *choice=dyn_cast<SelectInst>(value)) {
      pending.push_back(choice->getTrueValue());pending.push_back(choice->getFalseValue());continue;
    }
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      pending.push_back(gep->getPointerOperand());continue;
    }
    if(auto *cast=dyn_cast<BitCastInst>(value)) {
      pending.push_back(cast->getOperand(0));continue;
    }
    return false; // Incoming capabilities, arbitrary integers and escapes.
  }
  return loaded;
}
inline bool loadedPointerRepresentation(llvm::Value &root) {
  return loadedPointerRepresentation(root,[](llvm::LoadInst &load) {
    return numericPointerRead(load);
  });
}
// A source pointer argument used solely for comparisons and full-slot address
// observations supplies representation bits, not a consumed reference. Every
// use, including siblings of this derived view, must be closed; source argument
// annotations remain excluded, except untrusted address observations and
// compiler-inferred object roles used solely to recover layout. The caller
// keeps its lifetime obligations; the destination acquires neither ownership
// nor a dereference capability.
static inline bool argumentPointerRepresentation(llvm::Value &root) {
  using namespace llvm;
  Value *value=&root;
  SmallPtrSet<Value *,16> seen;
  while(seen.insert(value).second) {
    if(auto *argument=dyn_cast<Argument>(value)) {
      if(argument->hasByValAttr() || argument->hasInAllocaAttr() ||
          argument->hasPreallocatedAttr())return false;
      auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(scalarArgumentSource(*argument,true,false,true)));
      return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getAnnotations().empty() && !pointer->getDWARFAddressSpace() &&
          pointer->getSizeInBits()==64 && numericPointerRead(*argument);
    }
    if(auto *gep=dyn_cast<GetElementPtrInst>(value))value=gep->getPointerOperand();
    else if(auto *cast=dyn_cast<BitCastInst>(value))value=cast->getOperand(0);
    else return false;
  }
  return false;
}
} // namespace ebpfos
