// SPDX-License-Identifier: GPL-2.0-only
// Recover constant slot facts before every call to a closed leaf.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/KnownBits.h"
#include <map>
#include <optional>
using namespace llvm;
namespace {
struct Slots {
  Type *element = nullptr;
  uint64_t count = 0, bytes = 0;
  std::map<uint64_t, Constant *> values;
  SmallVector<LoadInst *, 8> loads;
};

// Enumerate every use: neither an escaped address nor an unknown writer can
// be repaired by a later successful-looking initializer.
bool describeSlots(GlobalVariable &global, const DataLayout &layout, Slots &slots) {
  if (!global.hasLocalLinkage() || !global.hasInitializer() ||
      global.isExternallyInitialized() || global.isThreadLocal() ||
      global.getAddressSpace() != 0) return false;
  Type *type = global.getValueType();
  if (type->isPointerTy()) { slots.element = type; slots.count = 1; }
  else if (auto *array = dyn_cast<ArrayType>(type)) {
    if (!array->getElementType()->isIntegerTy() || array->getNumElements() < 2) return false;
    slots.element = array->getElementType(); slots.count = array->getNumElements();
  } else return false;
  auto size = layout.getTypeStoreSize(slots.element);
  if (size.isScalable()) return false;
  slots.bytes = size.getFixedValue();
  if (!slots.bytes) return false;
  SmallVector<Value *, 16> work{&global};
  SmallPtrSet<Value *, 16> seen;
  while (!work.empty()) {
    Value *pointer = work.pop_back_val();
    if (!seen.insert(pointer).second) continue;
    for (User *user : pointer->users()) {
      if (auto *gep = dyn_cast<GEPOperator>(user)) {
        if (gep->getPointerOperand() != pointer || gep->getPointerAddressSpace() != 0) return false;
        work.push_back(cast<Value>(user)); continue;
      }
      if (auto *load = dyn_cast<LoadInst>(user)) {
        if (load->getPointerOperand() != pointer || load->isVolatile() ||
            load->isAtomic()) return false;
        // Inspection may use a vector load of several cells. It cannot
        // mutate the table and remains untouched; recover scalar slots only.
        if (load->getType() == slots.element) slots.loads.push_back(load);
        continue;
      }
      auto *store = dyn_cast<StoreInst>(user);
      if (!store || store->getPointerOperand() != pointer ||
          store->getValueOperand() == pointer ||
          store->isVolatile() || store->isAtomic() ||
          store->getValueOperand()->getType() != slots.element) return false;
      int64_t offset = 0;
      if (GetPointerBaseWithConstantOffset(pointer, offset, layout) != &global ||
          offset < 0 || uint64_t(offset) % slots.bytes ||
          uint64_t(offset) / slots.bytes >= slots.count) return false;
      auto *value = dyn_cast<Constant>(store->getValueOperand());
      if (!value || isa<UndefValue>(value) || isa<PoisonValue>(value)) return false;
      if (slots.element->isIntegerTy() && !isa<ConstantInt>(value)) return false;
      if (slots.element->isPointerTy()) {
        auto *object = dyn_cast<GlobalVariable>(getUnderlyingObject(value));
        if (!object || !object->hasLocalLinkage() || !object->hasInitializer() ||
            object->getAddressSpace() != 0 || layout.isNonIntegralPointerType(value->getType())) return false;
      }
      uint64_t slot = uint64_t(offset) / slots.bytes;
      auto found = slots.values.find(slot);
      if (found != slots.values.end() && found->second != value) return false;
      slots.values[slot] = value;
    }
  }
  return slots.values.size() == slots.count;
}

StoreInst *reachingSlot(BasicBlock *, BasicBlock::iterator, GlobalVariable &,
    int64_t, uint64_t, const DataLayout &, SmallPtrSetImpl<BasicBlock *> &);
bool boundedIndex(Value *, CallInst &, uint64_t, const DataLayout &);

// Upper bound of a nonnegative offset in this concrete caller. Only source
// arithmetic and fully initialized table values participate; no assumptions.
std::optional<uint64_t> offsetBound(Value *value, CallInst &call, const DataLayout &layout) {
  auto knownBound = [](const KnownBits &known) -> std::optional<uint64_t> {
    if (!known.isNonNegative() || known.getMaxValue().getActiveBits() > 63) return std::nullopt;
    return known.getMaxValue().getZExtValue();
  };
  if (auto *argument = dyn_cast<Argument>(value)) {
    if (argument->getParent() != call.getCalledFunction()) return std::nullopt;
    return knownBound(computeKnownBits(call.getArgOperand(argument->getArgNo()), layout, 0, nullptr, &call));
  }
  if (auto *constant = dyn_cast<ConstantInt>(value))
    return constant->isNegative() || constant->getValue().getActiveBits() > 63
        ? std::nullopt : std::optional<uint64_t>(constant->getZExtValue());
  if (auto *cast = dyn_cast<CastInst>(value)) {
    if (cast->getOpcode() != Instruction::ZExt && cast->getOpcode() != Instruction::SExt) return std::nullopt;
    return offsetBound(cast->getOperand(0), call, layout);
  }
  if (auto *operation = dyn_cast<BinaryOperator>(value)) {
    auto left = offsetBound(operation->getOperand(0), call, layout);
    auto right = offsetBound(operation->getOperand(1), call, layout);
    if (!left || !right) return std::nullopt;
    uint64_t bound;
    if (operation->getOpcode() == Instruction::Add) {
      if (*left > UINT64_MAX - *right) return std::nullopt;
      bound = *left + *right;
    } else if (operation->getOpcode() == Instruction::Mul) {
      if (*right && *left > UINT64_MAX / *right) return std::nullopt;
      bound = *left * *right;
    } else return std::nullopt;
    // Exclude modular wrap in the original operation's width.
    if (APInt(64, bound).getActiveBits() >= value->getType()->getIntegerBitWidth()) return std::nullopt;
    return bound;
  }
  auto *load = dyn_cast<LoadInst>(value);
  if (!load || load->isVolatile() || load->isAtomic()) return std::nullopt;
  auto *gep = dyn_cast<GetElementPtrInst>(load->getPointerOperand());
  auto *table = gep ? dyn_cast<GlobalVariable>(gep->getPointerOperand()) : nullptr;
  Slots slots;
  if (!table || !describeSlots(*table, layout, slots) || !slots.element->isIntegerTy() ||
      load->getType() != slots.element ||
      gep->getSourceElementType() != table->getValueType() || gep->getNumIndices() != 2 ||
      !isa<ConstantInt>(gep->getOperand(1)) || !cast<ConstantInt>(gep->getOperand(1))->isZero() ||
      !boundedIndex(gep->getOperand(2), call, slots.count, layout)) return std::nullopt;
  uint64_t maximum = 0;
  for (const auto &cell : slots.values) {
    if (cell.first > uint64_t(INT64_MAX) / slots.bytes ||
        cell.first * slots.bytes > uint64_t(INT64_MAX) - slots.bytes) return std::nullopt;
    auto *constant = cast<ConstantInt>(cell.second);
    if (constant->isNegative() || constant->getValue().getActiveBits() > 63) return std::nullopt;
    SmallPtrSet<BasicBlock *, 16> path;
    auto *store = reachingSlot(call.getParent(), call.getIterator(), *table,
        cell.first * slots.bytes, slots.bytes, layout, path);
    if (!store || store->getValueOperand() != constant) return std::nullopt;
    maximum = std::max(maximum, constant->getZExtValue());
  }
  return maximum;
}

// Follow only pointer-derived address arithmetic, never a forged integer.
Value *addressBase(Value *pointer, CallInst &call, const DataLayout &layout, uint64_t &maximum) {
  while (true) {
    if (auto *gep = dyn_cast<GEPOperator>(pointer)) {
      APInt constant(layout.getIndexSizeInBits(0), 0);
      std::optional<uint64_t> offset;
      if (gep->accumulateConstantOffset(layout, constant)) {
        if (!constant.isNegative() && constant.getActiveBits() <= 63) offset = constant.getZExtValue();
      } else if (gep->getSourceElementType()->isIntegerTy(8) && gep->getNumIndices() == 1)
        offset = offsetBound(gep->getOperand(1), call, layout);
      if (!offset || maximum > uint64_t(INT64_MAX) - *offset) return nullptr;
      maximum += *offset;
      pointer = gep->getPointerOperand(); continue;
    }
    auto *cast = dyn_cast<IntToPtrInst>(pointer);
    if (!cast) return getUnderlyingObject(pointer);
    auto *sum = dyn_cast<BinaryOperator>(cast->getOperand(0));
    if (!sum || sum->getOpcode() != Instruction::Add ||
        cast->getAddressSpace() != 0 || layout.isNonIntegralPointerType(cast->getType()) ||
        layout.getPointerTypeSizeInBits(cast->getType()) != sum->getType()->getIntegerBitWidth() ||
        layout.getIndexTypeSizeInBits(cast->getType()) != sum->getType()->getIntegerBitWidth()) return nullptr;
    Value *base = nullptr, *offsetValue = nullptr;
    for (unsigned position = 0; position < 2; ++position)
      if (auto *word = dyn_cast<PtrToIntOperator>(sum->getOperand(position))) {
        if (base) return nullptr;
        if (word->getPointerOperand()->getType() == cast->getType()) {
          base = word->getPointerOperand(); offsetValue = sum->getOperand(1 - position);
        }
      }
    if (!base) return nullptr;
    auto offset = offsetBound(offsetValue, call, layout);
    if (!offset || maximum > uint64_t(INT64_MAX) - *offset) return nullptr;
    maximum += *offset;
    pointer = base;
  }
}

GlobalVariable *storeObject(StoreInst &store, CallInst &call, const DataLayout &layout) {
  uint64_t maximum = 0;
  Value *base = addressBase(store.getPointerOperand(), call, layout, maximum);
  auto validExtent = [&](GlobalVariable *object) -> GlobalVariable * {
    if (!object || !object->hasLocalLinkage() || !object->hasInitializer() ||
        object->getAddressSpace() != 0) return nullptr;
    auto extent = layout.getTypeAllocSize(object->getValueType());
    auto width = layout.getTypeStoreSize(store.getValueOperand()->getType());
    if (extent.isScalable() || width.isScalable() || maximum > extent.getFixedValue() ||
        width.getFixedValue() > extent.getFixedValue() - maximum) return nullptr;
    return object;
  };
  if (auto *object = dyn_cast_or_null<GlobalVariable>(base)) return validExtent(object);
  auto *load = dyn_cast_or_null<LoadInst>(base);
  if (!load || load->isVolatile() || load->isAtomic() || !load->getType()->isPointerTy()) return nullptr;
  auto *slot = dyn_cast<GlobalVariable>(load->getPointerOperand());
  Slots producer;
  if (!slot || !describeSlots(*slot, layout, producer) || !producer.element->isPointerTy()) return nullptr;
  SmallPtrSet<BasicBlock *, 16> path;
  auto *storeBeforeCall = reachingSlot(call.getParent(), call.getIterator(), *slot,
      0, producer.bytes, layout, path);
  if (!storeBeforeCall || storeBeforeCall->getValueOperand() != producer.values[0]) return nullptr;
  // A constant subobject producer requires its own offset proof; keep this
  // pilot to an actual complete object's base, not a silently stripped GEP.
  auto *object = dyn_cast<GlobalVariable>(producer.values[0]);
  return object != slot ? validExtent(object) : nullptr;
}

// A defined leaf may update a distinct owned pointee. Keep every original
// store, including READ_ONCE/WRITE_ONCE ordering; exclude unknown effects.
bool callPreservesSlot(CallInst &call, GlobalVariable &slot, const DataLayout &layout) {
  auto *callee = call.getCalledFunction();
  if (!callee || callee->isDeclaration() || callee->isIntrinsic() ||
      call.getNumOperandBundles() || call.isMustTailCall()) return false;
  for (Instruction &instruction : instructions(callee)) {
    if (isa<LoadInst>(instruction)) continue;
    if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      auto *object = storeObject(*store, call, layout);
      if (!object || object == &slot || store->isAtomic()) return false;
    } else if (instruction.mayWriteToMemory()) return false;
  }
  return true;
}

StoreInst *reachingSlot(BasicBlock *block, BasicBlock::iterator before,
    GlobalVariable &global, int64_t target, uint64_t bytes,
    const DataLayout &layout, SmallPtrSetImpl<BasicBlock *> &path) {
  if (!path.insert(block).second) return nullptr;
  auto finish = [&](StoreInst *store) { path.erase(block); return store; };
  while (before != block->begin()) {
    Instruction &instruction = *--before;
    if (!instruction.mayWriteToMemory()) continue;
    if (auto *call = dyn_cast<CallInst>(&instruction)) {
      if (callPreservesSlot(*call, global, layout)) continue;
      return finish(nullptr);
    }
    auto *store = dyn_cast<StoreInst>(&instruction);
    if (!store || store->isVolatile() || store->isAtomic()) return finish(nullptr);
    int64_t offset = 0;
    Value *base = GetPointerBaseWithConstantOffset(store->getPointerOperand(), offset, layout);
    if (base != &global) {
      if (isa<AllocaInst>(base) || isa<GlobalVariable>(base)) continue;
      return finish(nullptr);
    }
    auto size = layout.getTypeStoreSize(store->getValueOperand()->getType());
    if (size.isScalable() || size.getFixedValue() > INT64_MAX || offset > INT64_MAX - int64_t(size.getFixedValue()))
      return finish(nullptr);
    if (offset == target && size.getFixedValue() == bytes) return finish(store);
    if (offset < target + int64_t(bytes) && target < offset + int64_t(size.getFixedValue())) return finish(nullptr);
  }
  StoreInst *result = nullptr;
  for (BasicBlock *predecessor : predecessors(block)) {
    auto *store = reachingSlot(predecessor, predecessor->end(), global, target, bytes, layout, path);
    if (!store || (result && result != store)) return finish(nullptr);
    result = store;
  }
  return finish(result);
}

bool privateConsumers(Function &function, GlobalVariable &slot,
    const DataLayout &layout, SmallVectorImpl<CallInst *> &callers) {
  if (!function.hasLocalLinkage() || function.isVarArg()) return false;
  for (User *user : function.users()) {
    auto *call = dyn_cast<CallInst>(user);
    if (!call || call->getCalledFunction() != &function ||
        call->getFunction() == &function || call->getNumOperandBundles() ||
        call->isMustTailCall()) return false;
    callers.push_back(call);
  }
  if (callers.empty()) return false;
  for (Instruction &instruction : instructions(function)) {
    // READ_ONCE is a volatile load and LLVM conservatively treats it as a
    // memory clobber. Retain it. It cannot change these ordinary private
    // slots: their addresses never escape and every writer is enumerated.
    if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      if (store->isAtomic()) return false;
      for (CallInst *call : callers) {
        auto *object = storeObject(*store, *call, layout);
        if (!object || object == &slot) return false;
      }
    } else if (!isa<LoadInst>(instruction) && instruction.mayWriteToMemory()) return false;
    if (auto *call = dyn_cast<CallBase>(&instruction))
      if (call->isInlineAsm() || !call->getCalledFunction() ||
          !call->getCalledFunction()->isIntrinsic()) return false;
  }
  return true;
}

// A source array index is either a formal or its integer extension. Prove
// every actual index valid; do not insert a mask, check or assume.
bool boundedIndex(Value *index, CallInst &call, uint64_t count, const DataLayout &layout) {
  auto *argument = dyn_cast<Argument>(index);
  auto *extension = dyn_cast<CastInst>(index);
  if (!argument && extension &&
      (extension->getOpcode() == Instruction::SExt || extension->getOpcode() == Instruction::ZExt))
    argument = dyn_cast<Argument>(extension->getOperand(0));
  if (!argument || argument->getParent() != call.getCalledFunction() ||
      !argument->getType()->isIntegerTy()) return false;
  KnownBits known = computeKnownBits(call.getArgOperand(argument->getArgNo()), layout, 0, nullptr, &call);
  if (extension) {
    unsigned width = index->getType()->getIntegerBitWidth();
    known = extension->getOpcode() == Instruction::SExt ? known.sext(width) : known.zext(width);
  }
  // GEP sign-extends narrow indices and truncates wide ones. The unsigned
  // maximum alone would incorrectly admit direct i1 true as index -1.
  // Require the original index to fit the positive pointer-index range.
  return known.isNonNegative() &&
      known.getMaxValue().getActiveBits() < layout.getIndexSizeInBits(0) &&
      known.getMaxValue().getActiveBits() <= 64 && known.getMaxValue().getZExtValue() < count;
}

struct PrivateGlobalFacts : PassInfoMixin<PrivateGlobalFacts> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const DataLayout &layout = module.getDataLayout();
    unsigned changed = 0;
    SmallPtrSet<Function *, 16> recovered;
    for (GlobalVariable &global : module.globals()) {
      Slots slots;
      if (!describeSlots(global, layout, slots)) continue;
      APInt first(1, 0), step(1, 0);
      if (slots.element->isIntegerTy()) {
        first = cast<ConstantInt>(slots.values[0])->getValue();
        step = cast<ConstantInt>(slots.values[1])->getValue() - first;
        bool affine = true;
        for (const auto &slot : slots.values)
          if (cast<ConstantInt>(slot.second)->getValue() != first + step * slot.first) affine = false;
        if (!affine) continue;
      }
      for (LoadInst *load : slots.loads) {
        SmallVector<CallInst *, 8> callers;
        if (!privateConsumers(*load->getFunction(), global, layout, callers)) continue;
        Value *index = nullptr;
        if (slots.element->isIntegerTy()) {
          auto *gep = dyn_cast<GetElementPtrInst>(load->getPointerOperand());
          if (!gep || gep->getPointerOperand() != &global || gep->getSourceElementType() != global.getValueType() ||
              gep->getNumIndices() != 2 || !isa<ConstantInt>(gep->getOperand(1)) ||
              !cast<ConstantInt>(gep->getOperand(1))->isZero()) continue;
          index = gep->getOperand(2);
        } else if (load->getPointerOperand() != &global) continue;
        bool proven = true;
        for (CallInst *call : callers) {
          if (index && !boundedIndex(index, *call, slots.count, layout)) { proven = false; break; }
          for (const auto &slot : slots.values) {
            if (slot.first > uint64_t(INT64_MAX) / slots.bytes ||
                slot.first * slots.bytes > uint64_t(INT64_MAX) - slots.bytes) { proven = false; break; }
            SmallPtrSet<BasicBlock *, 16> path;
            auto *store = reachingSlot(call->getParent(), call->getIterator(), global,
                slot.first * slots.bytes, slots.bytes, layout, path);
            if (!store || store->getValueOperand() != slot.second) { proven = false; break; }
          }
          if (!proven) break;
        }
        if (!proven) continue;
        IRBuilder<> builder(load); builder.SetCurrentDebugLocation(load->getDebugLoc());
        Value *value = slots.values[0];
        if (index) {
          Value *actualIndex = builder.CreateSExtOrTrunc(index, slots.element);
          value = builder.CreateAdd(ConstantInt::get(module.getContext(), first),
              builder.CreateMul(actualIndex, ConstantInt::get(module.getContext(), step)));
        }
        errs() << "private_global_fact " << load->getFunction()->getName() << " slot="
               << global.getName() << " cells=" << slots.count << '\n';
        recovered.insert(load->getFunction());
        load->replaceAllUsesWith(value); load->eraseFromParent(); ++changed;
      }
    }
    // Pointer-sized integer addition is address arithmetic, not integer
    // authority. Recover its original capability as a non-inbounds byte GEP.
    SmallVector<IntToPtrInst *, 8> casts;
    for (Function *function : recovered)
      for (Instruction &instruction : instructions(function))
        if (auto *cast = dyn_cast<IntToPtrInst>(&instruction)) casts.push_back(cast);
    for (IntToPtrInst *cast : casts) {
      auto *sum = dyn_cast<BinaryOperator>(cast->getOperand(0));
      if (!sum || sum->getOpcode() != Instruction::Add || sum->hasNoUnsignedWrap() || sum->hasNoSignedWrap()) continue;
      Value *base = nullptr, *offset = nullptr;
      for (unsigned position = 0; position < 2; ++position) {
        Value *word = sum->getOperand(position);
        if (auto *convert = dyn_cast<PtrToIntOperator>(word)) {
          base = convert->getPointerOperand(); offset = sum->getOperand(1 - position); break;
        }
      }
      if (!base || base->getType() != cast->getType() ||
          cast->getAddressSpace() != 0 || layout.isNonIntegralPointerType(base->getType()) ||
          layout.getPointerTypeSizeInBits(base->getType()) != sum->getType()->getIntegerBitWidth() ||
          layout.getIndexTypeSizeInBits(base->getType()) != sum->getType()->getIntegerBitWidth()) continue;
      IRBuilder<> builder(cast); builder.SetCurrentDebugLocation(cast->getDebugLoc());
      Value *pointer = builder.CreateGEP(builder.getInt8Ty(), base, offset, "capability.offset");
      cast->replaceAllUsesWith(pointer); cast->eraseFromParent(); ++changed;
    }
    errs() << "PRIVATE_GLOBAL_FACTS changes=" << changed << '\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "private-global-facts", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
            ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-private-global-facts") return false;
          passes.addPass(PrivateGlobalFacts()); return true;
        });
      }};
}
