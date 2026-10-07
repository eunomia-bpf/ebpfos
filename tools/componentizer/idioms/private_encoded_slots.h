// SPDX-License-Identifier: GPL-2.0-only
// Preserve a proven private encoded word's pointer base as compiler state.
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/IntrinsicsBPF.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Transforms/Utils/Local.h"
namespace ebpfos {
using namespace llvm;
using EncodedSlot = std::pair<AllocaInst *, int64_t>;

// Only finite constant-offset private addresses, including selects and PHIs.
inline bool encodedSlotAddresses(Value *value, int64_t extra,
    const DataLayout &layout, SmallVectorImpl<EncodedSlot> &slots,
    SmallPtrSetImpl<Value *> &path) {
  if (!value->getType()->isPointerTy() ||
      layout.isNonIntegralPointerType(value->getType()) ||
      cast<PointerType>(value->getType())->getAddressSpace() != 0 ||
      !path.insert(value).second) return false;
  int64_t offset = 0, total = 0;
  Value *base = GetPointerBaseWithConstantOffset(value, offset, layout);
  bool valid = !AddOverflow(extra, offset, total);
  if (valid && isa<AllocaInst>(base)) {
    auto *allocation = cast<AllocaInst>(base);
    auto *count = dyn_cast<ConstantInt>(allocation->getArraySize());
    TypeSize bytes = layout.getTypeAllocSize(allocation->getAllocatedType());
    uint64_t size = 0;
    valid = count && !bytes.isScalable() && count->getValue().getActiveBits() <= 63 &&
        bytes.getFixedValue() && count->getZExtValue() <= UINT64_MAX / bytes.getFixedValue();
    if (valid) {
      size = bytes.getFixedValue() * count->getZExtValue();
      valid = total >= 0 && uint64_t(total) <= size && size - uint64_t(total) >= 8;
    }
    if (valid && !is_contained(slots, EncodedSlot(allocation, total)))
      slots.push_back({allocation, total});
  } else if (valid && isa<SelectInst>(base)) {
    auto *select = cast<SelectInst>(base);
    valid = encodedSlotAddresses(select->getTrueValue(), total, layout, slots, path) &&
            encodedSlotAddresses(select->getFalseValue(), total, layout, slots, path);
  } else if (valid && isa<PHINode>(base)) {
    for (Value *input : cast<PHINode>(base)->incoming_values())
      if (!encodedSlotAddresses(input, total, layout, slots, path)) { valid = false; break; }
  } else valid = false;
  path.erase(value);
  return valid;
}

inline bool encodedSlotAddresses(Value *value, const DataLayout &layout,
                                 SmallVectorImpl<EncodedSlot> &slots) {
  SmallPtrSet<Value *, 16> path;
  return encodedSlotAddresses(value, 0, layout, slots, path);
}

// Track possible private-address bytes through SSA and private storage. A
// relational comparison is a scalar observation, not a retained alias.
inline bool closedEncodedSlotFunction(Function &function,
    SmallPtrSetImpl<Value *> &addresses) {
  for (Instruction &instruction : instructions(function))
    if (isa<AllocaInst>(instruction)) addresses.insert(&instruction);
  bool changed = true;
  while (changed) {
    changed = false;
    for (Instruction &instruction : instructions(function)) {
      if (instruction.getType()->isVoidTy() || isa<ICmpInst>(instruction) ||
          isa<CallBase>(instruction)) continue;
      bool derived = false;
      if (auto *select = dyn_cast<SelectInst>(&instruction))
        derived = addresses.contains(select->getTrueValue()) ||
                  addresses.contains(select->getFalseValue());
      else for (Value *operand : instruction.operands())
        derived |= addresses.contains(operand);
      if (derived && addresses.insert(&instruction).second) changed = true;
    }
  }
  const DataLayout &layout = function.getParent()->getDataLayout();
  for (Instruction &instruction : instructions(function)) {
    if (auto *call = dyn_cast<CallBase>(&instruction)) {
      auto *intrinsic = dyn_cast<IntrinsicInst>(call);
      if (!intrinsic) return false;
      switch (intrinsic->getIntrinsicID()) {
      case Intrinsic::dbg_value: case Intrinsic::dbg_declare:
      case Intrinsic::dbg_assign: case Intrinsic::dbg_label:
      case Intrinsic::lifetime_start: case Intrinsic::lifetime_end: break;
      // LLVM inserts this target marker while preserving a Boolean branch
      // condition. It has no memory effect; keep the marker itself intact.
      // Address-carrying forms need propagation through the call and remain
      // outside this proof, as do conditions containing private address bits.
      case Intrinsic::bpf_passthrough:
        if (!intrinsic->getType()->isIntegerTy(1) || intrinsic->arg_size() != 2 ||
            !intrinsic->getArgOperand(1)->getType()->isIntegerTy(1) ||
            addresses.contains(intrinsic->getArgOperand(1))) return false;
        break;
      case Intrinsic::memset:
        if (addresses.contains(cast<MemSetInst>(intrinsic)->getValue())) return false;
        break;
      default: return false;
      }
    }
    if (auto *ret = dyn_cast<ReturnInst>(&instruction))
      if (ret->getReturnValue() && addresses.contains(ret->getReturnValue())) return false;
    if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      if (!addresses.contains(store->getValueOperand())) continue;
      SmallVector<EncodedSlot, 8> targets;
      if (!encodedSlotAddresses(store->getPointerOperand(), layout, targets)) return false;
    }
  }
  return true;
}

inline Value *encodedWordBase(Value *word, const APInt &lowMask,
                             const DataLayout &layout, Instruction *context) {
  if (!word->getType()->isIntegerTy(64) || isa<UndefValue>(word) || isa<PoisonValue>(word))
    return nullptr;
  KnownBits known = computeKnownBits(word, layout, 0, nullptr, context);
  if ((known.Zero | lowMask).isAllOnes())
    return ConstantPointerNull::get(PointerType::getUnqual(word->getContext()));
  Value *pointer = nullptr, *tag = nullptr;
  if (auto *integer = dyn_cast<PtrToIntInst>(word)) pointer = integer->getPointerOperand();
  else if (auto *bits = dyn_cast<BinaryOperator>(word)) {
    if (bits->getOpcode() != Instruction::Or && bits->getOpcode() != Instruction::Add)
      return nullptr;
    auto *integer = dyn_cast<PtrToIntInst>(bits->getOperand(0));
    tag = bits->getOperand(1);
    if (!integer) { integer = dyn_cast<PtrToIntInst>(bits->getOperand(1)); tag = bits->getOperand(0); }
    if (!integer || isa<UndefValue>(tag) || isa<PoisonValue>(tag)) return nullptr;
    known = computeKnownBits(tag, layout, 0, nullptr, context);
    if (!(known.Zero | lowMask).isAllOnes()) return nullptr;
    pointer = integer->getPointerOperand();
  }
  // This pilot retains an actual whole private object's capability. Unknown
  // aligned integers and public parameter promises do not establish it.
  auto *allocation = dyn_cast_or_null<AllocaInst>(pointer);
  if (!allocation || allocation->getAddressSpace() != 0 ||
      getKnownAlignment(pointer, layout, context).value() <= lowMask.getZExtValue())
    return nullptr;
  return pointer;
}

// Mirror the source address selection, selecting private compiler slots.
inline Value *mapEncodedSlotAddress(Value *address, int64_t extra,
    const DataLayout &layout, MapVector<EncodedSlot, AllocaInst *> &shadows,
    DenseMap<std::pair<Value *, int64_t>, Value *> &cache) {
  auto key = std::make_pair(address, extra);
  if (auto it = cache.find(key); it != cache.end()) return it->second;
  int64_t offset = 0;
  Value *base = GetPointerBaseWithConstantOffset(address, offset, layout);
  int64_t total = extra + offset; // Already checked by the address proof.
  Value *result = nullptr;
  if (auto *allocation = dyn_cast<AllocaInst>(base)) result = shadows[{allocation, total}];
  else if (auto *select = dyn_cast<SelectInst>(base)) {
    IRBuilder<> builder(select); builder.SetCurrentDebugLocation(select->getDebugLoc());
    result = builder.CreateSelect(select->getCondition(),
        mapEncodedSlotAddress(select->getTrueValue(), total, layout, shadows, cache),
        mapEncodedSlotAddress(select->getFalseValue(), total, layout, shadows, cache),
        "encoded.base.slot");
  } else if (auto *original = dyn_cast<PHINode>(base)) {
    auto *phi = PHINode::Create(PointerType::getUnqual(address->getContext()),
        original->getNumIncomingValues(), "encoded.base.slot", original);
    phi->setDebugLoc(original->getDebugLoc());
    cache[key] = phi;
    for (unsigned index = 0; index < original->getNumIncomingValues(); ++index)
      phi->addIncoming(mapEncodedSlotAddress(original->getIncomingValue(index),
          total, layout, shadows, cache), original->getIncomingBlock(index));
    result = phi;
  }
  cache[key] = result;
  return result;
}

inline unsigned recoverPrivateEncodedSlots(Module &module) {
  const DataLayout &layout = module.getDataLayout();
  if (layout.getPointerSizeInBits(0) != 64 || layout.getIndexSizeInBits(0) != 64 ||
      layout.isNonIntegralAddressSpace(0)) return 0;
  unsigned recovered = 0;
  for (Function &function : module) {
    if (function.isDeclaration()) continue;
    SmallPtrSet<Value *, 32> addresses;
    if (!closedEncodedSlotFunction(function, addresses)) continue;
    DominatorTree dominance(function);
    SmallVector<BinaryOperator *, 4> decoders;
    for (Instruction &instruction : instructions(function))
      if (auto *bits = dyn_cast<BinaryOperator>(&instruction))
        if (bits->getOpcode() == Instruction::And) decoders.push_back(bits);
    for (BinaryOperator *decoder : decoders) {
      auto *mask = dyn_cast<ConstantInt>(decoder->getOperand(1));
      auto *load = dyn_cast<LoadInst>(decoder->getOperand(0));
      if (!mask || !load) { mask = dyn_cast<ConstantInt>(decoder->getOperand(0)); load = dyn_cast<LoadInst>(decoder->getOperand(1)); }
      if (!mask || !load || !load->getType()->isIntegerTy(64) ||
          load->isVolatile() || load->isAtomic()) continue;
      APInt lowMask = ~mask->getValue();
      if (lowMask.isZero() || lowMask.isAllOnes() || !lowMask.isMask()) continue;
      SmallVector<EncodedSlot, 8> slots;
      if (!encodedSlotAddresses(load->getPointerOperand(), layout, slots)) continue;
      MapVector<Instruction *, Value *> producers;
      SmallVector<EncodedSlot, 8> initialized;
      bool unsupported = false;
      for (Instruction &instruction : instructions(function)) {
        if (!instruction.mayWriteToMemory()) continue;
        Value *target = nullptr, *word = nullptr;
        uint64_t width = 0;
        if (auto *store = dyn_cast<StoreInst>(&instruction)) {
          target = store->getPointerOperand(); word = store->getValueOperand();
          TypeSize bytes = layout.getTypeStoreSize(word->getType());
          if (bytes.isScalable()) { unsupported = true; break; }
          width = bytes.getFixedValue();
        } else if (auto *read = dyn_cast<LoadInst>(&instruction)) {
          // LLVM treats volatile reads as potential memory effects. A full
          // word read of an unescaped ordinary alloca cannot modify its bytes;
          // preserve its volatility and order. Public/MMIO and atomic reads
          // have no such local contract here, and decoder reads stay ordinary.
          SmallVector<EncodedSlot, 8> observed;
          if (read->isVolatile() && !read->isAtomic() &&
              read->getType()->isIntegerTy(64) &&
              encodedSlotAddresses(read->getPointerOperand(), layout, observed)) continue;
          unsupported = true; break;
        } else if (auto *set = dyn_cast<MemSetInst>(&instruction)) {
          target = set->getRawDest();
          auto *length = dyn_cast<ConstantInt>(set->getLength());
          if (!length || length->getValue().getActiveBits() > 63) { unsupported = true; break; }
          width = length->getZExtValue();
        } else if (isa<DbgInfoIntrinsic>(instruction) ||
                   (isa<IntrinsicInst>(instruction) &&
                    (cast<IntrinsicInst>(instruction).getIntrinsicID() == Intrinsic::lifetime_start ||
                     cast<IntrinsicInst>(instruction).getIntrinsicID() == Intrinsic::lifetime_end))) continue;
        else { unsupported = true; break; }
        SmallVector<EncodedSlot, 8> targets;
        if (!encodedSlotAddresses(target, layout, targets)) {
          if (addresses.contains(target)) { unsupported = true; break; }
          continue; // Unescaped local storage cannot alias an outside pointer.
        }
        bool overlaps = false, exact = true;
        for (auto candidate : targets) {
          bool targetExact = false;
          for (auto slot : slots) {
            if (candidate.first != slot.first) continue;
            uint64_t delta = candidate.second <= slot.second ? uint64_t(slot.second - candidate.second) : 0;
            if ((candidate.second <= slot.second && delta < width) ||
                (candidate.second > slot.second && candidate.second - slot.second < 8)) {
              overlaps = true;
              targetExact |= candidate == slot && width == 8;
            }
          }
          exact &= targetExact;
        }
        if (!overlaps) continue;
        auto *store = dyn_cast<StoreInst>(&instruction);
        Value *base = exact && store && !store->isVolatile() && !store->isAtomic()
            ? encodedWordBase(word, lowMask, layout, store) : nullptr;
        if (!base) { unsupported = true; break; }
        producers[store] = base;
        if (targets.size() == 1 && dominance.dominates(store, load) &&
            !is_contained(initialized, targets.front())) initialized.push_back(targets.front());
      }
      if (unsupported || initialized.size() != slots.size()) continue;
      MapVector<EncodedSlot, AllocaInst *> shadows;
      IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
      for (auto slot : slots)
        shadows[slot] = entry.CreateAlloca(PointerType::getUnqual(module.getContext()),
                                         nullptr, "encoded.base");
      DenseMap<std::pair<Value *, int64_t>, Value *> cache;
      for (auto &producer : producers) {
        auto *store = cast<StoreInst>(producer.first);
        IRBuilder<> builder(store); builder.SetCurrentDebugLocation(store->getDebugLoc());
        builder.CreateStore(producer.second, mapEncodedSlotAddress(store->getPointerOperand(),
            0, layout, shadows, cache));
      }
      IRBuilder<> builder(decoder); builder.SetCurrentDebugLocation(decoder->getDebugLoc());
      Value *base = builder.CreateLoad(PointerType::getUnqual(module.getContext()),
          mapEncodedSlotAddress(load->getPointerOperand(), 0, layout, shadows, cache),
          "encoded.base.value");
      decoder->replaceAllUsesWith(builder.CreatePtrToInt(base, decoder->getType()));
      decoder->eraseFromParent();
      errs() << "private_encoded_slot " << function.getName() << " slots=" << slots.size()
             << " producers=" << producers.size() << " low_mask=" << lowMask << '\n';
      ++recovered;
    }
  }
  errs() << "PRIVATE_ENCODED_SLOTS decoders=" << recovered << '\n';
  return recovered;
}
} // namespace ebpfos
