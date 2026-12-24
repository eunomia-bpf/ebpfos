// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// Return one representative allocation only when a scalar array base choice
// selects globals with exactly the same actual layout. No input pointer,
// nullable base, offset address or cyclic join can supply an allocation.
inline llvm::GlobalVariable *fixedGlobalAllocation(llvm::Value *base) {
  using namespace llvm;
  SmallPtrSet<Value *, 16> active;
  DenseMap<Value *, GlobalVariable *> known;
  auto allocation = [&](auto &&self, Value *value, unsigned depth) -> GlobalVariable * {
    if (depth > 32 || !active.insert(value).second) return nullptr;
    if (auto found = known.find(value); found != known.end()) {
      active.erase(value); return found->second;
    }
    GlobalVariable *result = nullptr;
    if (auto *global = dyn_cast<GlobalVariable>(value)) {
      if (global->hasDefinitiveInitializer() && !global->isThreadLocal() &&
          !global->getAddressSpace() && !global->getSection().contains("percpu"))
        result = global;
    } else {
      SmallVector<Value *, 8> inputs;
      if (auto *select = dyn_cast<SelectInst>(value))
        inputs = {select->getTrueValue(), select->getFalseValue()};
      else if (auto *phi = dyn_cast<PHINode>(value))
        inputs.append(phi->incoming_values().begin(), phi->incoming_values().end());
      for (Value *input : inputs) {
        auto *next = self(self, input, depth + 1);
        auto *array = next ? dyn_cast<ArrayType>(next->getValueType()) : nullptr;
        if (!array || !array->getElementType()->isIntegerTy() ||
            (result && result->getValueType() != array)) { result = nullptr; break; }
        result = next;
      }
    }
    active.erase(value);
    known[value] = result;
    return result;
  };
  return allocation(allocation, base, 0);
}
// Scalarized record accesses retain one row address and constant field offsets.
// Check the complete use graph before refining that row's existing index.
inline unsigned boundFixedIntegerArrayRows(llvm::Function &function,
    llvm::ScalarEvolution &evolution, llvm::function_ref<bool(llvm::GlobalVariable &)> nativeArray) {
  using namespace llvm;
  const auto &layout = function.getParent()->getDataLayout();
  if (!Triple(function.getParent()->getTargetTriple()).isBPF() ||
      layout.getIndexSizeInBits(0) != 64 || layout.getPointerSizeInBits(0) != 64 ||
      layout.isNonIntegralAddressSpace(0)) return 0;
  auto integers = [&](auto &&self, Type *type) -> bool {
    if (type->isIntegerTy()) return true;
    if (auto *array = dyn_cast<ArrayType>(type)) return self(self, array->getElementType());
    auto *record = dyn_cast<StructType>(type);
    return record && !record->isOpaque() && llvm::all_of(record->elements(),
        [&](Type *field) { return self(self, field); });
  };
  DominatorTree dominance(function);
  // Prove a nonnegative child index against source control flow, without
  // inserting a new guard or changing the original memory operation.
  auto below = [&](auto &&self, Value *value, uint64_t limit,
                   Instruction *context, unsigned depth) -> bool {
    auto *type = dyn_cast<IntegerType>(value->getType());
    if (!type || type->getBitWidth() > 64 || !limit || depth > 8) return false;
    unsigned width = type->getBitWidth();
    if (width < 64 && limit >= (uint64_t(1) << width)) return true;
    APInt bound(width, limit);
    if (computeKnownBits(value, layout, 0, nullptr, context, &dominance)
            .getMaxValue().ult(bound) ||
        evolution.getUnsignedRange(evolution.getSCEV(value)).getUnsignedMax().ult(bound) ||
        isImpliedByDomCondition(CmpInst::ICMP_ULT, value,
            ConstantInt::get(type, limit), context, layout).value_or(false)) return true;
    if (auto *extend = dyn_cast<ZExtInst>(value))
      return self(self, extend->getOperand(0), limit, context, depth + 1);
    auto *shift = dyn_cast<BinaryOperator>(value);
    auto *amount = shift ? dyn_cast<ConstantInt>(shift->getOperand(1)) : nullptr;
    if (!amount || (shift->getOpcode() != Instruction::LShr &&
                    shift->getOpcode() != Instruction::AShr)) return false;
    unsigned bits = amount->getLimitedValue(64);
    if (bits >= width || limit > (UINT64_MAX >> bits)) return false;
    // A signed shift needs a nonnegative input before it can use the same
    // unsigned bound. ZExt from a narrower source establishes this directly.
    if (shift->getOpcode() == Instruction::AShr &&
        !computeKnownBits(shift->getOperand(0), layout, 0, nullptr, context,
                          &dominance).isNonNegative()) return false;
    return self(self, shift->getOperand(0), limit << bits, context, depth + 1);
  };
  struct Plan { GetElementPtrInst *row; unsigned operand; uint64_t count; };
  SmallVector<Plan, 8> plans;
  for (Instruction &instruction : instructions(function)) {
    auto *row = dyn_cast<GetElementPtrInst>(&instruction);
    if (!row) continue;
    auto *global = fixedGlobalAllocation(row->getPointerOperand());
    bool resident = !global;
    if (resident) global = dyn_cast<GlobalVariable>(row->getPointerOperand());
    if (!global) continue;
    auto *array = dyn_cast<ArrayType>(global->getValueType());
    // Binding removes the initializer. Only recover a whole row of an
    // exact resident array, never a scalar reinterpretation of its storage.
    if (resident && (!array || row->getResultElementType() != array->getElementType() ||
                     !nativeArray(*global))) continue;
    bool scalarView = row->getNumIndices() == 1 &&
        row->getSourceElementType()->isIntegerTy() &&
        (!array || row->getSourceElementType() != array->getElementType());
    auto *view = dyn_cast<ArrayType>(row->getSourceElementType());
    // A prefix array view can cover later fields in the same dense allocation.
    // Use the full cell count, so defined accesses beyond the prefix survive.
    bool prefixView = !array && view && row->getNumIndices() == 2 &&
        view->getElementType()->isIntegerTy();
    if (!array && !scalarView && !prefixView) continue;
    Type *element = scalarView ? row->getSourceElementType() :
        prefixView ? view->getElementType() : array->getElementType();
    uint64_t count = scalarView || prefixView ? 0 : array->getNumElements();
    // Bit operations use an integer-word view of scalar or nested bitmap
    // storage. Recover cells only from its exact allocation: every leaf has
    // this integer type, and record offsets/extent contain no padding.
    if (scalarView || prefixView) {
      if (!element->isIntegerTy() || element->getIntegerBitWidth() < 8 ||
          element->getIntegerBitWidth() > 64 ||
          !isPowerOf2_32(element->getIntegerBitWidth())) continue;
      uint64_t bytes = layout.getTypeAllocSize(element).getFixedValue();
      auto dense = [&](auto &&self, Type *type, unsigned depth) -> bool {
        if (depth > 32 || !type->isSized()) return false;
        if (type == element) { ++count; return true; }
        auto *nested = dyn_cast<ArrayType>(type);
        auto *fields = dyn_cast<StructType>(type);
        if ((!nested && !fields) || (fields && fields->isOpaque())) return false;
        uint64_t begin = count;
        if (nested) {
          // Check one element's layout, then account for the complete array.
          if (!nested->getNumElements() || !self(self, nested->getElementType(), depth + 1))
            return false;
          uint64_t cells = count - begin;
          if (nested->getNumElements() > (UINT64_MAX - begin) / cells) return false;
          count = begin + cells * nested->getNumElements();
        } else {
          auto *offsets = layout.getStructLayout(fields);
          for (unsigned i = 0; i < fields->getNumElements(); ++i) {
            if (offsets->getElementOffset(i) != (count - begin) * bytes ||
                !self(self, fields->getElementType(i), depth + 1)) return false;
          }
        }
        auto extent = layout.getTypeAllocSize(type);
        return !extent.isScalable() && count > begin &&
            count - begin <= UINT64_MAX / bytes &&
            extent.getFixedValue() == (count - begin) * bytes;
      };
      if (!dense(dense, global->getValueType(), 0)) continue;
    }
    if (!count) continue;
    bool record = element->isAggregateType();
    if ((!record && !element->isIntegerTy()) || !element->isSized() || !integers(integers, element)) continue;
    unsigned operand = 0;
    if (row->getSourceElementType() == element && row->getNumIndices() == 1) operand = 1;
    if (array && row->getSourceElementType() == array && row->getNumIndices() >= 2)
      if (auto *zero = dyn_cast<ConstantInt>(row->getOperand(1)); zero && zero->isZero()) operand = 2;
    if (prefixView)
      if (auto *zero = dyn_cast<ConstantInt>(row->getOperand(1)); zero && zero->isZero()) operand = 2;
    if (!operand) continue;
    Value *index = row->getOperand(operand);
    auto *integer = dyn_cast<IntegerType>(index->getType());
    auto allocation = layout.getTypeAllocSize(element);
    if (!integer || isa<Constant>(index) || allocation.isScalable() || !allocation.getFixedValue()) continue;
    uint64_t stride = allocation.getFixedValue();
    // LLVM may combine the row and its constant member indices into one
    // GEP. Recover the same row-relative displacement rather than requiring
    // a separate row pointer. A second variable index is not a fixed field.
    uint64_t offset = 0;
    if (row->getNumOperands() > operand + 1) {
      if (!record) continue;
      MapVector<Value *, APInt> terms;
      APInt displacement(64, 0);
      if (!row->collectOffset(layout, 64, terms, displacement) ||
          terms.size() != 1 || terms.begin()->first != index ||
          terms.begin()->second != stride || displacement.isNegative() ||
          displacement.getZExtValue() >= stride) continue;
      bool fixed = true;
      for (unsigned i = operand + 1; i < row->getNumOperands(); ++i)
        fixed &= isa<ConstantInt>(row->getOperand(i));
      if (!fixed) continue;
      offset = displacement.getZExtValue();
    }
    unsigned width = integer->getBitWidth();
    if (width > 64 || APInt(width, count).getZExtValue() != count || APInt(width, count).isNegative()) continue;
    if (computeKnownBits(index, layout, 0, nullptr, row).getMaxValue().ult(APInt(width, count))) continue;
    if (auto *remainder = dyn_cast<BinaryOperator>(index); remainder && remainder->getOpcode() == Instruction::URem)
      if (auto *divisor = dyn_cast<ConstantInt>(remainder->getOperand(1)); divisor && divisor->getZExtValue() <= count) continue;
    if (!row->isInBounds()) {
      ConstantRange range = evolution.getSignedRange(evolution.getSCEV(index));
      bool overflow = false;
      APInt scale(64, stride);
      if (scale.isNegative()) continue;
      range.getSignedMin().sextOrTrunc(64).smul_ov(scale, overflow);
      if (overflow) continue;
      APInt high = range.getSignedMax().sextOrTrunc(64).smul_ov(scale, overflow);
      if (overflow) continue;
      high.sadd_ov(APInt(64, stride - 1), overflow);
      if (overflow) continue;
    }
    SmallVector<std::pair<Value *, uint64_t>, 8> pending{{row, offset}};
    SmallPtrSet<Value *, 16> seen;
    bool accessed = false, supported = true, written = false;
    SmallVector<LoadInst *, 8> witnesses;
    SmallVector<CallBase *, 4> calls;
    while (!pending.empty() && supported) {
      auto [address, offset] = pending.pop_back_val();
      if (!seen.insert(address).second) continue;
      for (Use &use : address->uses()) {
        User *user = use.getUser();
        if (auto *field = dyn_cast<GetElementPtrInst>(user); field && &use == &field->getOperandUse(0)) {
          APInt displacement(64, 0);
          uint64_t child = 0;
          if (field->accumulateConstantOffset(layout, displacement)) {
            if (displacement.isNegative() || displacement.getZExtValue() >= stride - offset) {
              supported = false; break;
            }
            child = displacement.getZExtValue();
          } else {
            MapVector<Value *, APInt> terms;
            if (!record || !field->collectOffset(layout, 64, terms, displacement) ||
                terms.size() != 1 || displacement.isNegative() ||
                displacement.getZExtValue() >= stride - offset ||
                terms.begin()->second.isNegative() || terms.begin()->second.isZero()) {
              supported = false; break;
            }
            uint64_t scale = terms.begin()->second.getZExtValue();
            uint64_t start = displacement.getZExtValue();
            uint64_t cells = (stride - offset - start) / scale;
            // GEP sign-extends narrow indices. An unsigned range alone must
            // not admit their negative half, even for a very large row.
            auto *childType = dyn_cast<IntegerType>(terms.begin()->first->getType());
            uint64_t limit = childType && childType->getBitWidth() <= 64 ?
                std::min(cells, uint64_t(1) << (childType->getBitWidth() - 1)) : 0;
            if (!limit || !below(below, terms.begin()->first, limit, field, 0)) {
              supported = false; break;
            }
            child = start + (cells - 1) * scale;
          }
          pending.emplace_back(field, offset + child);
          continue;
        }
        // A later call can retain the original row only after a scalar load
        // within that row has executed. Defined execution of that witness
        // implies the original row is in the actual allocation. The modulo
        // is then identity even if the call observes the pointer itself.
        if (auto *call = dyn_cast<CallBase>(user); record && call &&
            call->getCalledFunction() && call->isArgOperand(&use) &&
            !call->hasOperandBundles()) { calls.push_back(call); continue; }
        Type *value = nullptr;
        if (auto *load = dyn_cast<LoadInst>(user); load && !load->isAtomic() && &use == &load->getOperandUse(0))
          value = load->getType();
        if (auto *store = dyn_cast<StoreInst>(user); store && !store->isAtomic() && &use == &store->getOperandUse(1))
          value = store->getValueOperand()->getType();
        // A complete scalar-cell RMW has the same access domain. Preserve
        // its original instruction, ordering, volatility and operand bits.
        if (auto *atomic = dyn_cast<AtomicRMWInst>(user); atomic && !record &&
            &use == &atomic->getOperandUse(0)) value = atomic->getValOperand()->getType();
        if (!value || !value->isIntegerTy() || value->getIntegerBitWidth() < 8 ||
            value->getIntegerBitWidth() > 64 || !isPowerOf2_32(value->getIntegerBitWidth()) ||
            layout.getTypeStoreSize(value) > stride - offset ||
            (!record && (offset || layout.getTypeStoreSize(value) != stride))) { supported = false; break; }
        if (isa<StoreInst, AtomicRMWInst>(user)) written = true;
        if (auto *load = dyn_cast<LoadInst>(user)) witnesses.push_back(load);
        accessed = true;
      }
    }
    for (auto *call : calls)
      supported &= llvm::any_of(witnesses, [&](LoadInst *load) {
        return dominance.dominates(load, call);
      });
    // A resident update can be one word RMW, one packed store, or a
    // scalarized write through several field addresses. Ordinary reads and
    // escaping addresses keep their existing lowering.
    if (resident && (!written || !calls.empty())) continue;
    if (supported && accessed) plans.push_back({row, operand, count});
  }
  for (auto [row, operand, count] : plans) {
    Value *index = row->getOperand(operand);
    IRBuilder<> builder(row); builder.SetCurrentDebugLocation(row->getDebugLoc());
    row->setOperand(operand, builder.CreateURem(index, ConstantInt::get(index->getType(), count), "array.row.index"));
    errs() << "FIXED_INTEGER_ARRAY_ROW " << function.getName() << " elements=" << count << '\n';
  }
  return plans.size();
}
// A record's prefix array can retain an array-typed GEP after LLVM removes
// the enclosing record address. Its declared row count is not the allocation
// extent: later rows may still reach bytes in the real global. Refine only
// the complete integer read/RMW offset against that actual allocation.
inline unsigned boundGlobalRecordFieldAccesses(llvm::Function &function,
                                            llvm::ScalarEvolution &evolution) {
  using namespace llvm;
  const auto &layout = function.getParent()->getDataLayout();
  if (!Triple(function.getParent()->getTargetTriple()).isBPF() ||
      layout.getIndexSizeInBits(0) != 64 || layout.getPointerSizeInBits(0) != 64 ||
      layout.isNonIntegralAddressSpace(0)) return 0;
  struct Plan { GetElementPtrInst *address; Value *index; uint64_t count; };
  SmallVector<Plan, 8> plans;
  for (Instruction &instruction : instructions(function)) {
    auto *address = dyn_cast<GetElementPtrInst>(&instruction);
    auto *global = address ? dyn_cast<GlobalVariable>(address->getPointerOperand()) : nullptr;
    // An external declaration has no initializer, but its declared type is
    // still the extent this unit promises for the object, which is what the
    // verifier bounds against. A single type-punned index (``gep i64, ptr
    // @mask, i64 %word``) reaches the same bytes as a record field, and is
    // bounded by that same extent.
    unsigned indices = address ? address->getNumIndices() : 0;
    if (!global || !(global->hasDefinitiveInitializer() || global->isDeclaration()) ||
        !global->getValueType()->isStructTy() || !global->getValueType()->isSized() ||
        global->isThreadLocal() || global->getAddressSpace() ||
        global->getSection().contains("percpu") || (indices != 1 && indices < 3)) continue;
    Type *storage = address->getResultElementType();
    Type *field = storage;
    unsigned depth = 0;
    while (field && !field->isIntegerTy() && depth++ < 32) {
      if (auto *record = dyn_cast<StructType>(field);
          record && !record->isOpaque() && record->getNumElements() == 1)
        field = record->getElementType(0);
      else if (auto *array = dyn_cast<ArrayType>(field); array && array->getNumElements() == 1)
        field = array->getElementType();
      else field = nullptr;
    }
    if (!field || !field->isIntegerTy() || field->getIntegerBitWidth() < 8 ||
        field->getIntegerBitWidth() > 64 || !isPowerOf2_32(field->getIntegerBitWidth())) continue;
    if (layout.getTypeAllocSize(storage) != layout.getTypeStoreSize(field)) continue;
    MapVector<Value *, APInt> terms;
    APInt displacement(64, 0);
    if (!address->collectOffset(layout, 64, terms, displacement) || terms.size() != 1 ||
        terms.begin()->second.isNegative() || terms.begin()->second.isZero() ||
        displacement.isNegative()) continue;
    Value *index = terms.begin()->first;
    auto *integer = dyn_cast<IntegerType>(index->getType());
    if (!integer || integer->getBitWidth() > 64 || isa<Constant>(index)) continue;
    uint64_t stride = terms.begin()->second.getZExtValue();
    uint64_t offset = displacement.getZExtValue();
    uint64_t bytes = layout.getTypeStoreSize(field).getFixedValue();
    auto allocation = layout.getTypeAllocSize(global->getValueType());
    if (allocation.isScalable() || bytes > stride - offset % stride ||
        allocation.getFixedValue() < offset + bytes) continue;
    // A field beyond the prefix admits negative indices into earlier bytes.
    // Refine it only when the existing signed index range is nonnegative;
    // retaining the full allocation then preserves every defined position.
    ConstantRange range = evolution.getSignedRange(evolution.getSCEV(index));
    if (offset >= stride && range.getSignedMin().isNegative()) continue;
    uint64_t count = (allocation.getFixedValue() - offset - bytes) / stride + 1;
    unsigned width = integer->getBitWidth();
    if (APInt(width, count).getZExtValue() != count || APInt(width, count).isNegative()) continue;
    if (computeKnownBits(index, layout, 0, nullptr, address).getMaxValue().ult(APInt(width, count))) continue;
    if (auto *remainder = dyn_cast<BinaryOperator>(index); remainder && remainder->getOpcode() == Instruction::URem)
      if (auto *divisor = dyn_cast<ConstantInt>(remainder->getOperand(1)); divisor && divisor->getZExtValue() <= count) continue;
    if (!address->isInBounds()) {
      bool overflow = false;
      APInt scale(64, stride);
      APInt low = range.getSignedMin().sextOrTrunc(64).smul_ov(scale, overflow);
      if (overflow) continue;
      APInt high = range.getSignedMax().sextOrTrunc(64).smul_ov(scale, overflow);
      if (overflow) continue;
      low.sadd_ov(displacement, overflow);
      if (overflow) continue;
      high = high.sadd_ov(APInt(64, offset + bytes - 1), overflow);
      if (overflow) continue;
    }
    bool accessed = false, supported = true;
    for (User *user : address->users()) {
      auto *load = dyn_cast<LoadInst>(user);
      auto *atomic = dyn_cast<AtomicRMWInst>(user);
      bool read = load && !load->isAtomic() && load->getPointerOperand() == address && load->getType() == field;
      bool update = atomic && atomic->getPointerOperand() == address && atomic->getValOperand()->getType() == field;
      if (!read && !update) {
        supported = false; break;
      }
      accessed = true;
    }
    if (supported && accessed) plans.push_back({address, index, count});
  }
  for (auto [address, index, count] : plans) {
    IRBuilder<> builder(address); builder.SetCurrentDebugLocation(address->getDebugLoc());
    Value *bounded = builder.CreateURem(index, ConstantInt::get(index->getType(), count), "record.allocation.index");
    address->replaceUsesOfWith(index, bounded);
    errs() << "GLOBAL_RECORD_FIELD_INDEX " << function.getName() << " positions=" << count << '\n';
  }
  return plans.size();
}
// A direct access based on this allocated array is defined only inside it.
// Refine the otherwise undefined index with an unsigned remainder of the
// actual extent, leaving every defined access and its ordering unchanged.
// Pointer escapes/further arithmetic and possibly wrapping GEPs do not supply
// this access-domain argument. No memory or pointer contract is introduced.
inline unsigned boundFixedGlobalArrayIndices(llvm::Function &function,
                                            llvm::ScalarEvolution &evolution,
                                            llvm::function_ref<bool(llvm::GlobalVariable &)> nativeArray) {
  using namespace llvm;
  if (!Triple(function.getParent()->getTargetTriple()).isBPF()) return 0;
  const auto &layout = function.getParent()->getDataLayout();
  SmallVector<GetElementPtrInst *, 8> geps;
  for (Instruction &instruction : instructions(function))
    if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) geps.push_back(gep);
  // Query loop ranges before modifying any expression used by the analysis.
  struct IndexPlan { GetElementPtrInst *gep; unsigned operand; uint64_t count; uint64_t columns = 0; };
  SmallVector<IndexPlan, 8> plans;
  struct CountPlan { llvm::ICmpInst *comparison; unsigned side; uint64_t count; };
  SmallVector<CountPlan, 4> countPlans;
  for (GetElementPtrInst *gep : geps) {
    // GEP may index the row type directly when the outer zero was folded.
    auto *array = dyn_cast<ArrayType>(gep->getSourceElementType());
    unsigned operand = 2;
    if (gep->getSourceElementType()->isStructTy()) {
      auto *base = dyn_cast<GlobalVariable>(gep->getPointerOperand());
      array = base ? dyn_cast<ArrayType>(base->getValueType()) : nullptr;
      if (!array || array->getElementType() != gep->getSourceElementType()) continue;
      operand = 1;
    } else {
      if (!array || gep->getNumIndices() < 2) continue;
      auto *zero = dyn_cast<ConstantInt>(gep->getOperand(1));
      if (!zero || !zero->isZero()) continue;
    }
    if (!array->getNumElements() || gep->getNumIndices() < operand) continue;
    Value *index = gep->getOperand(operand);
    if (isa<Constant>(index)) continue;
    auto *global = fixedGlobalAllocation(gep->getPointerOperand());
    if (!global) {
      // A signed BPF load already extends the index in one instruction.
      // Replacing its extension with a mask costs an extra instruction and
      // splits the value from other uses of the original loaded field.
      if (auto *extend = dyn_cast<SExtInst>(index);
          extend && isa<LoadInst>(extend->getOperand(0))) continue;
      global = dyn_cast<GlobalVariable>(gep->getPointerOperand());
      if (!global || global->getValueType() != array || !nativeArray(*global)) continue;
    } else if (global->getValueType() != array) continue;
    auto *integer = dyn_cast<IntegerType>(index->getType());
    Type *element = array->getElementType();
    if (!integer ||
        !element->isSized() || layout.getTypeAllocSize(element).isScalable()) continue;
    uint64_t stride = layout.getTypeAllocSize(element).getFixedValue();
    // Copying one complete cell witnesses its extent in the entire table.
    // A negative column can reach the preceding row, so only the combined
    // index can be bounded. Signed 32-bit indices and a table smaller than
    // 2 GiB keep both scaled terms and their sum within signed 64 bits.
    if (auto *inner = dyn_cast<ArrayType>(element); inner &&
        gep->getNumIndices() == 3 && gep->hasOneUse() && stride &&
        !gep->getPointerAddressSpace() && layout.getIndexSizeInBits(0) == 64 &&
        array->getNumElements() <= INT32_MAX / stride) {
      auto *copy = dyn_cast<MemCpyInst>(*gep->user_begin());
      auto *length = copy ? dyn_cast<ConstantInt>(copy->getLength()) : nullptr;
      auto narrow = [&](Value *value) {
        return value->getType()->isIntegerTy(64) &&
               ComputeNumSignBits(value, layout, 0, nullptr, gep) >= 33;
      };
      if (length && copy->getRawSource() == gep && !copy->isVolatile() &&
          length->equalsInt(layout.getTypeAllocSize(inner->getElementType()).getFixedValue()) &&
          narrow(index) && narrow(gep->getOperand(3))) {
        plans.push_back({gep, operand, array->getNumElements() * inner->getNumElements(),
                         inner->getNumElements()});
        continue;
      }
    }
    // A whole scalar cell keeps the existing access graph. An exact scalar
    // field of a larger record may instead be accessed directly: its constant
    // displacement must stay wholly within one row of the actual allocation.
    // Bounding that address changes no loaded/stored pointer capability.
    bool fieldAccess = gep->getNumIndices() > operand;
    Type *field = gep->getResultElementType();
    // LLVM can fold trailing zero indices through nested records and
    // arrays. Their first element has the same displacement.
    // Leave single-cell rows to the existing whole-cell access graph.
    while (field->isAggregateType()) {
      if (auto *record = dyn_cast<StructType>(field)) {
        if (!record->getNumElements() || (!fieldAccess && record->getNumElements() == 1)) break;
        field = record->getElementType(0);
      } else {
        auto *nested = cast<ArrayType>(field);
        if (!nested->getNumElements()) break;
        field = nested->getElementType();
      }
      fieldAccess = true;
    }
    APInt displacement(layout.getIndexSizeInBits(0), 0);
    if (fieldAccess) {
      bool integerField = field->isIntegerTy() && field->getIntegerBitWidth() >= 8 &&
          field->getIntegerBitWidth() <= 64 && isPowerOf2_32(field->getIntegerBitWidth());
      bool pointerField = field->isPointerTy() && !field->getPointerAddressSpace() &&
          !layout.isNonIntegralPointerType(field);
      if (layout.getIndexSizeInBits(0) != 64 || (!integerField && !pointerField)) continue;
      MapVector<Value *, APInt> terms;
      if (!gep->collectOffset(layout, displacement.getBitWidth(), terms, displacement) ||
          terms.size() != 1 || terms.begin()->first != index ||
          terms.begin()->second != stride || displacement.isNegative() ||
          displacement.getZExtValue() >= stride ||
          layout.getTypeStoreSize(field) > stride - displacement.getZExtValue()) continue;
      for (unsigned i = operand + 1; i < gep->getNumOperands(); ++i)
        if (!isa<ConstantInt>(gep->getOperand(i))) { field = nullptr; break; }
      if (!field) continue;
    }
    if (auto *record = dyn_cast<StructType>(element); record && !fieldAccess) {
      if (record->getNumElements() != 1) continue;
      element = record->getElementType(0);
    }
    if (!stride || (!fieldAccess && ((!element->isIntegerTy() && !element->isPointerTy()) ||
        stride > 8 || layout.getTypeStoreSize(element) != stride))) continue;
    unsigned width = integer->getBitWidth();
    unsigned pointerWidth = layout.getIndexSizeInBits(0);
    if (width > pointerWidth || width > 64 ||
        APInt(width, array->getNumElements()).getZExtValue() != array->getNumElements() ||
        APInt(width, array->getNumElements()).isNegative()) continue;
    // KnownBits rounds a non-power-of-two remainder's range up to its bit
    // mask. Recognize the exact divisor as well, so repeated runs are stable.
    if (auto *remainder = dyn_cast<BinaryOperator>(index);
        remainder && remainder->getOpcode() == Instruction::URem)
      if (auto *divisor = dyn_cast<ConstantInt>(remainder->getOperand(1));
          divisor && divisor->getZExtValue() <= array->getNumElements()) continue;
    if (computeKnownBits(index, layout, 0, nullptr, gep).getMaxValue().ult(
          APInt(width, array->getNumElements()))) continue;
    // Non-inbounds GEP arithmetic may wrap back into the same allocation.
    // The signed index range, scaling and displacement must not wrap; an
    // inbounds GEP already requires that for a defined executed access.
    unsigned significant = width - ComputeNumSignBits(index, layout, 0, nullptr, gep) + 1;
    if (!gep->isInBounds() && significant + Log2_64_Ceil(stride) >= pointerWidth) {
      // Loop induction often has a narrower signed range than KnownBits can
      // express. Use LLVM's range, with checked scaling and displacement,
      // solely to establish the same nonwrapping access-domain requirement.
      ConstantRange range = evolution.getSignedRange(evolution.getSCEV(index));
      bool overflow = false;
      APInt scale(pointerWidth, stride);
      if (scale.isNegative()) continue;
      APInt low = range.getSignedMin().sextOrTrunc(pointerWidth).smul_ov(scale, overflow);
      if (overflow) continue;
      APInt high = range.getSignedMax().sextOrTrunc(pointerWidth).smul_ov(scale, overflow);
      if (overflow) continue;
      low = low.sadd_ov(displacement, overflow);
      if (overflow) continue;
      high = high.sadd_ov(displacement, overflow);
      if (overflow) continue;
    }
    SmallVector<Value *, 8> pending{gep};
    SmallPtrSet<Value *, 16> seen;
    bool accessed = false, supported = true;
    SmallVector<LoadInst *, 4> directIntegerReads;
    while (!pending.empty() && supported) {
      Value *value = pending.pop_back_val();
      if (!seen.insert(value).second) continue;
      for (Use &use : value->uses()) {
        User *user = use.getUser();
        if (auto *load = dyn_cast<LoadInst>(user); load &&
            &use == &load->getOperandUse(0) && !load->isAtomic() &&
            (load->getType()->isIntegerTy() || load->getType()->isPointerTy()) &&
            (fieldAccess ? layout.getTypeStoreSize(load->getType()) ==
                 layout.getTypeStoreSize(field) :
             layout.getTypeStoreSize(load->getType()) == stride)) {
          accessed = true;
          if (value == gep && load->getType()->isIntegerTy()) directIntegerReads.push_back(load);
          continue;
        }
        if (auto *store = dyn_cast<StoreInst>(user); store &&
            &use == &store->getOperandUse(1) && !store->isAtomic() &&
            (store->getValueOperand()->getType()->isIntegerTy() ||
             store->getValueOperand()->getType()->isPointerTy()) &&
            layout.getTypeStoreSize(store->getValueOperand()->getType()) ==
                (fieldAccess ? layout.getTypeStoreSize(field) : stride)) {
          accessed = true; continue;
        }
        // A pointer join selects the address without changing its offset.
        // Check all uses of the result at the original field width as well.
        if (auto *select = dyn_cast<SelectInst>(user); select && select->getType()->isPointerTy()) {
          pending.push_back(select); continue;
        }
        if (auto *phi = dyn_cast<PHINode>(user); phi && phi->getType()->isPointerTy()) {
          pending.push_back(phi); continue;
        }
        supported = false; break;
      }
    }
    if (!supported || !accessed) continue;
    plans.push_back({gep, operand, array->getNumElements()});
    // A zero-based unit-step loop that reads this row in its header before
    // any branch cannot execute beyond the allocation on a defined path.
    // Limit its existing scalar exit count to that extent. Early exits and
    // all defined return values remain unchanged; no memory operation moves.
    auto *counter = dyn_cast<PHINode>(index);
    auto *recurrence = dyn_cast<SCEVAddRecExpr>(evolution.getSCEV(index));
    if (directIntegerReads.empty() || !counter || !recurrence) continue;
    const Loop *loop = recurrence->getLoop();
    if (!llvm::any_of(directIntegerReads, [&](LoadInst *read) {
          return isGuaranteedToExecuteForEveryIteration(read, loop);
        })) continue;
    BasicBlock *header = loop->getHeader(), *latch = loop->getLoopLatch();
    BasicBlock *preheader = loop->getLoopPredecessor();
    if (!latch || !preheader || gep->getParent() != header ||
        counter->getParent() != header || counter->getNumIncomingValues() != 2) continue;
    auto *initial = dyn_cast<ConstantInt>(counter->getIncomingValueForBlock(preheader));
    auto *advance = dyn_cast<BinaryOperator>(counter->getIncomingValueForBlock(latch));
    if (!initial || !initial->isZero() || !advance ||
        advance->getOpcode() != Instruction::Add || advance->getOperand(0) != counter) continue;
    auto *step = dyn_cast<ConstantInt>(advance->getOperand(1));
    auto *branch = dyn_cast<BranchInst>(latch->getTerminator());
    if (!step || !step->isOne() || !branch || !branch->isConditional()) continue;
    auto *comparison = dyn_cast<ICmpInst>(branch->getCondition());
    if (!comparison) continue;
    unsigned side = comparison->getOperand(0) == advance ? 1 : 0;
    auto predicate = comparison->getPredicate();
    if (!comparison->isEquality() && predicate != (side == 1 ? ICmpInst::ICMP_UGE : ICmpInst::ICMP_ULE) &&
        predicate != (side == 1 ? ICmpInst::ICMP_ULT : ICmpInst::ICMP_UGT)) continue;
    unsigned exitSide = predicate == ICmpInst::ICMP_EQ ||
        predicate == ICmpInst::ICMP_UGE || predicate == ICmpInst::ICMP_ULE ? 0 : 1;
    if (loop->contains(branch->getSuccessor(exitSide)) ||
        branch->getSuccessor(1 - exitSide) != header) continue;
    Value *end = comparison->getOperand(side);
    if (comparison->getOperand(1 - side) != advance || !loop->isLoopInvariant(end) ||
        evolution.getUnsignedRange(evolution.getSCEV(end)).getUnsignedMax().ule(
            APInt(width, array->getNumElements()))) continue;
    auto existing = llvm::find_if(countPlans, [&](const CountPlan &plan) {
      return plan.comparison == comparison;
    });
    if (existing == countPlans.end()) countPlans.push_back({comparison, side, array->getNumElements()});
    else existing->count = std::min(existing->count, array->getNumElements());
  }
  for (auto [comparison, side, count] : countPlans) {
    Value *end = comparison->getOperand(side);
    IRBuilder<> builder(comparison); builder.SetCurrentDebugLocation(comparison->getDebugLoc());
    auto *limit = ConstantInt::get(cast<IntegerType>(end->getType()), count);
    Value *bounded = builder.CreateBinaryIntrinsic(Intrinsic::umin, end, limit,
        nullptr, "array.loop.count");
    // If an unguarded zero count entered the source do-loop, equality would
    // never terminate before an early exit or an undefined row access. Keep
    // that entire defined prefix instead of terminating after its first row.
    if (comparison->isEquality())
      bounded = builder.CreateSelect(builder.CreateICmpEQ(end, ConstantInt::get(end->getType(), 0)),
          limit, bounded, "array.nonzero.count");
    comparison->setOperand(side, bounded);
    bool exitsWhenTrue = comparison->getPredicate() == ICmpInst::ICMP_EQ ||
        comparison->getPredicate() == ICmpInst::ICMP_UGE || comparison->getPredicate() == ICmpInst::ICMP_ULE;
    comparison->setPredicate(side == 1 ?
        (exitsWhenTrue ? ICmpInst::ICMP_UGE : ICmpInst::ICMP_ULT) :
        (exitsWhenTrue ? ICmpInst::ICMP_ULE : ICmpInst::ICMP_UGT));
    errs() << "FIXED_ARRAY_LOOP_COUNT " << function.getName() << " elements=" << count << '\n';
  }
  for (auto [gep, operand, count, columns] : plans) {
    Value *index = gep->getOperand(operand);
    IRBuilder<> builder(gep); builder.SetCurrentDebugLocation(gep->getDebugLoc());
    if (columns) {
      index = builder.CreateAdd(builder.CreateMul(index, builder.getInt64(columns)),
                                gep->getOperand(operand + 1), "array.cell.index");
      gep->setOperand(operand, builder.getInt64(0));
    }
    gep->setOperand(columns ? operand + 1 : operand,
        builder.CreateURem(index, ConstantInt::get(index->getType(), count),
                          "array.access.index"));
    errs() << "FIXED_ARRAY_INDEX " << function.getName() << " global="
           << gep->getPointerOperand()->getName() << " elements=" << count << '\n';
  }
  return plans.size();
}
} // namespace ebpfos
