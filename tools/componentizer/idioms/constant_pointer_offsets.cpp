// SPDX-License-Identifier: GPL-2.0-only
// Recover constant byte offsets in integral pointer round trips.
#include "fixed_global_array_indices.h"
#include "../btf_image_types.h"
#include "source_initializer_witnesses.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/KnownBits.h"
#include <cstdlib>
#include <functional>
#include <memory>
#include <optional>
namespace ebpfos {
#include "../btf/btf_storage_types.h"
}
using namespace llvm;
namespace {
struct BaseOffset { Value *base; APInt offset; };
std::optional<BaseOffset> recover(Value *value,const DataLayout &layout,
                                 unsigned addressSpace,unsigned depth=0) {
  if (depth>32) return std::nullopt;
  auto *op=dyn_cast<Operator>(value);if (!op) return std::nullopt;
  unsigned bits=layout.getPointerSizeInBits(addressSpace);
  if (!value->getType()->isIntegerTy(bits)) return std::nullopt;
  if (op->getOpcode()==Instruction::PtrToInt) {
    auto *pointer=dyn_cast<PointerType>(op->getOperand(0)->getType());
    if (!pointer || pointer->getAddressSpace()!=addressSpace ||
        layout.isNonIntegralPointerType(pointer)) return std::nullopt;
    return BaseOffset{op->getOperand(0),APInt(bits,0)};
  }
  if (op->getOpcode()!=Instruction::Add && op->getOpcode()!=Instruction::Sub &&
      op->getOpcode()!=Instruction::Or) return std::nullopt;
  Value *left=op->getOperand(0),*right=op->getOperand(1);
  if (isa<ConstantInt>(left) && op->getOpcode()!=Instruction::Sub) std::swap(left,right);
  auto *constant=dyn_cast<ConstantInt>(right);if (!constant) return std::nullopt;
  // OR is addition only when no set bit in the constant can already be set.
  // This also handles an OR formed by InstCombine from an aligned address.
  if (op->getOpcode()==Instruction::Or &&
      (constant->getValue() & ~computeKnownBits(left,layout).Zero)!=0) return std::nullopt;
  auto result=recover(left,layout,addressSpace,depth+1);if (!result) return std::nullopt;
  result->offset+=op->getOpcode()==Instruction::Sub?-constant->getValue():constant->getValue();
  return result;
}
// Integer reassociation can leave p - (i + q) or (i - q) + p before a
// narrowing use. Keep the difference wide so only scalars see the index.
bool separateIntegerIndex(Instruction &inst, const DataLayout &layout) {
  using namespace PatternMatch;
  if (!inst.getType()->isIntegerTy(64) || inst.use_empty() ||
      layout.isNonIntegralAddressSpace(0) || layout.getPointerSizeInBits(0) != 64)
    return false;
  Value *p, *q, *index;
  auto extended = m_CombineAnd(m_Value(index), m_ZExt(m_Value()));
  auto left = m_PtrToInt(m_Value(p)), right = m_PtrToInt(m_Value(q));
  if (!match(&inst, m_Sub(left, m_OneUse(m_c_Add(extended, right)))) &&
      !match(&inst, m_c_Add(m_OneUse(m_Sub(extended, right)), left)))
    return false;
  if (p->getType()->getPointerAddressSpace() || q->getType()->getPointerAddressSpace())
    return false;
  IRBuilder<> builder(&inst);
  Value *distance = builder.CreateSub(builder.CreatePtrToInt(p, inst.getType()),
                                      builder.CreatePtrToInt(q, inst.getType()), "base.distance");
  // Reassociation preserves the modular result, not intermediate no-wrap facts.
  inst.dropPoisonGeneratingFlags();
  inst.setOperand(0, distance);
  inst.setOperand(1, index);
  return true;
}
// A narrow distance (p + i) - (q + j) can select a 32-bit add on a pointer.
// Subtract the bases first so only the scalar distance is indexed. Integral
// byte GEP and subtraction wrap at the same width here. No common object,
// ordering or no-wrap property is needed for this identity.
bool separateByteIndex(Instruction *inst, const DataLayout &layout) {
  if (!inst->getType()->isIntegerTy(64) ||
      !inst->hasOneUse() || !isa<TruncInst>(*inst->user_begin())) return false;
  auto *left = dyn_cast<PtrToIntInst>(inst->getOperand(0));
  auto *right = dyn_cast<PtrToIntInst>(inst->getOperand(1));
  if (!left || !right || left->getPointerAddressSpace() || right->getPointerAddressSpace() ||
      layout.isNonIntegralAddressSpace(0) ||
      layout.getPointerSizeInBits(0) != 64 || layout.getIndexSizeInBits(0) != 64)
    return false;
  auto byteGEP = [](PtrToIntInst *bits) -> GetElementPtrInst * {
    auto *gep = dyn_cast<GetElementPtrInst>(bits->getPointerOperand());
    if (!bits->hasOneUse() || !gep || !gep->hasOneUse() || gep->getNumIndices() != 1 ||
        !gep->getSourceElementType()->isIntegerTy(8) || isa<Constant>(gep->getOperand(1)) ||
        !gep->getOperand(1)->getType()->isIntegerTy(64)) return nullptr;
    return gep;
  };
  auto *lhs = byteGEP(left), *rhs = byteGEP(right);
  if (!lhs && !rhs) return false;
  IRBuilder<> builder(inst);
  Value *a = lhs ? builder.CreatePtrToInt(lhs->getPointerOperand(), inst->getType()) : left;
  Value *b = rhs ? builder.CreatePtrToInt(rhs->getPointerOperand(), inst->getType()) : right;
  Value *distance = builder.CreateSub(a, b, "base.distance");
  if (lhs) distance = builder.CreateAdd(distance, lhs->getOperand(1), "indexed.distance");
  if (rhs) distance = builder.CreateSub(distance, rhs->getOperand(1), "remaining.distance");
  inst->replaceAllUsesWith(distance);
  inst->eraseFromParent();
  if (lhs) { left->eraseFromParent(); lhs->eraseFromParent(); }
  if (rhs) { right->eraseFromParent(); rhs->eraseFromParent(); }
  return true;
}
// The stack verifier needs natural alignment even for a packed source type.
// Move the private slot, leaving field offsets and access semantics intact.
bool alignStackSlot(Instruction &inst, const DataLayout &layout) {
  auto *load = dyn_cast<LoadInst>(&inst);
  auto *store = dyn_cast<StoreInst>(&inst);
  if (!load && !store) return false;
  Type *type = load ? load->getType() : store->getValueOperand()->getType();
  if (!type->isIntegerTy() && !type->isPointerTy()) return false;
  uint64_t width = layout.getTypeStoreSize(type).getFixedValue();
  if (width != 2 && width != 4 && width != 8) return false;
  Value *ptr = load ? load->getPointerOperand() : store->getPointerOperand();
  int64_t offset;
  auto *slot = dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(ptr, offset, layout));
  if (!slot || !slot->isStaticAlloca() || slot->isSwiftError() || slot->isUsedWithInAlloca() ||
      slot->getAlign() >= Align(width) || offset % int64_t(width) != 0)
    return false;
  slot->setAlignment(Align(width));
  return true;
}
// A volatile narrow word at an odd offset in a private stack object keeps
// its width through the backend (volatile stack accesses are not widened by
// the target legality rule). Replace it with naturally aligned volatile
// pieces of the same bytes in the same order. Only local stack memory can
// split one word access into several; other volatile objects stay intact.
bool splitVolatileStackAccess(Instruction &inst, const DataLayout &layout) {
  auto *load = dyn_cast<LoadInst>(&inst);
  auto *store = dyn_cast<StoreInst>(&inst);
  if (!load && !store) return false;
  auto *memory = load ? cast<Instruction>(load) : cast<Instruction>(store);
  if (!memory->isVolatile() || memory->isAtomic() || !layout.isLittleEndian()) return false;
  Type *type = load ? load->getType() : store->getValueOperand()->getType();
  if (!type->isIntegerTy()) return false;
  uint64_t width = layout.getTypeStoreSize(type).getFixedValue();
  if (width != 2 && width != 4 && width != 8) return false;
  Value *ptr = load ? load->getPointerOperand() : store->getPointerOperand();
  int64_t offset;
  auto *slot = dyn_cast<AllocaInst>(GetPointerBaseWithConstantOffset(ptr, offset, layout));
  if (!slot || !slot->isStaticAlloca() || slot->isSwiftError() || slot->isUsedWithInAlloca())
    return false;
  Align base = std::min(slot->getAlign(), Align(8));
  if (commonAlignment(base, offset).value() >= width) return false;
  SmallVector<std::pair<uint64_t, uint64_t>, 8> pieces;
  for (uint64_t pos = 0; pos < width;) {
    uint64_t remaining = width - pos;
    unsigned bits = width * 8;
    while (bits > remaining * 8) bits /= 2;
    while (bits > 8 && commonAlignment(base, offset + int64_t(pos)).value() < bits / 8)
      bits /= 2;
    pieces.push_back({pos, bits / 8});
    pos += bits / 8;
  }
  if (pieces.size() == 1) return false;
  IRBuilder<> builder(memory);
  builder.SetCurrentDebugLocation(memory->getDebugLoc());
  Type *word = builder.getIntNTy(width * 8);
  auto address = [&](uint64_t pos) -> Value * {
    return pos ? builder.CreateGEP(builder.getInt8Ty(), ptr, builder.getInt64(pos)) : ptr;
  };
  if (load) {
    Value *value = builder.getIntN(width * 8, 0);
    for (auto [pos, bytes] : pieces) {
      auto *part = builder.CreateAlignedLoad(builder.getIntNTy(bytes * 8), address(pos),
                                            Align(bytes), true);
      part->setVolatile(true);
      Value *extended = part;
      if (bytes * 8 < width * 8) extended = builder.CreateZExt(part, word);
      if (pos) extended = builder.CreateShl(extended, builder.getIntN(width * 8, pos * 8));
      value = builder.CreateOr(value, extended);
    }
    load->replaceAllUsesWith(value);
    load->eraseFromParent();
  } else {
    Value *value = store->getValueOperand();
    if (value->getType() != word) value = builder.CreateZExtOrTrunc(value, word);
    for (auto [pos, bytes] : pieces) {
      Value *part = value;
      if (pos) part = builder.CreateLShr(part, builder.getIntN(width * 8, pos * 8));
      if (part->getType() != builder.getIntNTy(bytes * 8))
        part = builder.CreateTrunc(part, builder.getIntNTy(bytes * 8));
      auto *piece = builder.CreateAlignedStore(part, address(pos), Align(bytes), true);
      piece->setVolatile(true);
    }
    store->eraseFromParent();
  }
  return true;
}


// Keep the zero-extended index visible to the scaled address calculation.
// For a one-based index the subtraction can otherwise make the multiplier
// appear unbounded. Both offsets wrap at index width. The intermediate
// address need not be in bounds, so neither new GEP carries that promise.
bool separateNegativeBias(GetElementPtrInst &gep, const DataLayout &layout) {
  if (!gep.getType()->isPointerTy() || gep.getPointerAddressSpace() ||
      layout.getIndexSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0))
    return false;
  for (Value *index : gep.indices()) {
    auto *add = dyn_cast<BinaryOperator>(index);
    if (!add || add->getOpcode() != Instruction::Add || !add->getType()->isIntegerTy(64) ||
        !isa<ZExtInst>(add->getOperand(0))) continue;
    auto *bias = dyn_cast<ConstantInt>(add->getOperand(1));
    if (!bias || !bias->isNegative()) continue;
    MapVector<Value *, APInt> terms;
    APInt offset(64, 0);
    if (!gep.collectOffset(layout, 64, terms, offset) || terms.size() != 1 ||
        terms.begin()->first != index) return false;
    SmallVector<Value *, 4> indices(gep.indices());
    std::replace(indices.begin(), indices.end(), index, add->getOperand(0));
    IRBuilder<> builder(&gep);
    Value *base = builder.CreateGEP(gep.getSourceElementType(), gep.getPointerOperand(), indices);
    APInt bytes = terms.begin()->second * bias->getValue();
    gep.replaceAllUsesWith(builder.CreateGEP(builder.getInt8Ty(), base,
        builder.getInt(bytes), "index.bias"));
    gep.eraseFromParent();
    return true;
  }
  return false;
}

struct ConstantPointerOffsets : PassInfoMixin<ConstantPointerOffsets> {
  std::unique_ptr<ebpfos::ImageTypes> types;
  // Binding drops the initializer. Match the allocated table and each
  // row's storage before refining the index. Field accesses stay intact.
  bool nativeArray(GlobalVariable &global) {
    auto *array = dyn_cast<ArrayType>(global.getValueType());
    if (!array || !global.isDeclaration() ||
        global.getSection() != ".ksyms" || global.getAddressSpace() || global.isThreadLocal())
      return false;
    const char *path = std::getenv("EBPFOS_TYPE_BTF");
    if (!path || !*path) return false;
    if (!types)
      types = std::make_unique<ebpfos::ImageTypes>(path, global.getParent()->getDataLayout(), false);
    if (!types->valid()) return false;
    auto &image = types->image;
    auto ids = image.storageVariables(global.getName());
    if (ids.size() != 1) return false;
    auto *var = image.type(ids.front());
    auto *type = image.type(image.strip(var->type));
    if (!type || !btf_is_array(type)) return false;
    // BTF can flatten the two dimensions into one sequence of cells.
    // The existing storage match still checks the full extent and leaf type.
    if (btf_array(type)->nelems != array->getNumElements()) {
      auto *inner = dyn_cast<ArrayType>(array->getElementType());
      uint64_t cells;
      if (!inner || __builtin_mul_overflow(array->getNumElements(), inner->getNumElements(), &cells) ||
          cells != btf_array(type)->nelems) return false;
    }
    if (!ebpfos::matchesStorage(*types, array, var->type)) return false;
    auto linkage = btf_var(var)->linkage;
    return linkage == BTF_VAR_GLOBAL_ALLOCATED ||
           (linkage == BTF_VAR_STATIC && types->storageIdentities(path).contains(
               global.getName(), types->layout.getTypeAllocSize(array).getFixedValue()));
  }

  PreservedAnalyses run(Function &function,FunctionAnalysisManager &analyses) {
    const auto &layout=function.getParent()->getDataLayout();
    auto resident = [&](GlobalVariable &global) { return nativeArray(global); };
    unsigned arrays = ebpfos::boundFixedGlobalArrayIndices(function,
        analyses.getResult<ScalarEvolutionAnalysis>(function), resident);
    // The first rule can change loop expressions queried by ScalarEvolution.
    if (arrays) analyses.getResult<ScalarEvolutionAnalysis>(function).forgetAllLoops();
    bool changed = ebpfos::boundFixedIntegerArrayRows(function,
        analyses.getResult<ScalarEvolutionAnalysis>(function), resident) != 0 || arrays != 0;
    changed |= ebpfos::boundGlobalRecordFieldAccesses(function,
        analyses.getResult<ScalarEvolutionAnalysis>(function)) != 0;
    SmallVector<Instruction *> instructions, differences;
    for (auto &inst:llvm::instructions(function)) {
      changed |= alignStackSlot(inst, layout);
      if (inst.getOpcode() == Instruction::Sub || inst.getOpcode() == Instruction::Add)
        changed |= separateIntegerIndex(inst, layout);
      instructions.push_back(&inst);
      if (inst.getOpcode() == Instruction::Sub) differences.push_back(&inst);
    }
    SmallVector<Instruction *, 8> split;
    for (auto *inst:instructions)
      if (splitVolatileStackAccess(*inst, layout)) { changed = true; split.push_back(inst); }
    llvm::erase_if(instructions, [&](Instruction *inst) {
      return llvm::is_contained(split, inst);
    });
    auto canRecover=[&](Operator *op)->std::optional<BaseOffset> {
      if (!op || op->getOpcode()!=Instruction::IntToPtr) return std::nullopt;
      auto *type=cast<PointerType>(op->getType());
      if (layout.isNonIntegralPointerType(type) ||
          layout.getIndexSizeInBits(type->getAddressSpace())!=layout.getPointerSizeInBits(type->getAddressSpace())) return std::nullopt;
      return recover(op->getOperand(0),layout,type->getAddressSpace());
    };
    // Replace casts at their definition, so PHI uses retain dominance and
    // nothing is inserted among a block's PHI instructions.
    for (auto *inst:instructions) if (isa<IntToPtrInst>(inst)) {
      auto result=canRecover(cast<Operator>(inst));if (!result) continue;
      IRBuilder<> builder(inst);builder.SetCurrentDebugLocation(inst->getDebugLoc());
      inst->replaceAllUsesWith(builder.CreateGEP(builder.getInt8Ty(),result->base,
                  ConstantInt::get(function.getContext(),result->offset),"constant.byte.offset"));
      changed=true;
    }
    // A cast can also be nested under a constant GEP in a load operand.
    DenseMap<Constant *,Constant *> cache;
    std::function<Constant *(Constant *)> canonical=[&](Constant *value)->Constant * {
      if (auto found=cache.find(value);found!=cache.end()) return found->second;
      auto *expr=dyn_cast<ConstantExpr>(value);if (!expr) return value;
      Constant *result=value;
      if (auto recovered=canRecover(cast<Operator>(expr))) {
        auto *offset=ConstantInt::get(function.getContext(),recovered->offset);
        result=ConstantExpr::getGetElementPtr(Type::getInt8Ty(function.getContext()),cast<Constant>(recovered->base),offset);
      } else {
        SmallVector<Constant *> operands;bool different=false;
        for (auto &operand:expr->operands()) {
          auto *next=canonical(cast<Constant>(operand.get()));
          operands.push_back(next);different|=next!=operand.get();
        }
        if (different) result=expr->getWithOperands(operands);
      }
      cache[value]=result;return result;
    };
    for (auto *inst:instructions) for (auto &operand:inst->operands())
      if (auto *constant=dyn_cast<Constant>(operand.get())) {
        auto *result=canonical(constant);
        if (result!=constant) {operand.set(result);changed=true;}
      }
    if (Triple(function.getParent()->getTargetTriple()).isBPF())
      for (auto *inst : instructions)
        if (auto *gep = dyn_cast<GetElementPtrInst>(inst))
          changed |= separateNegativeBias(*gep, layout);
    for (auto *inst : differences) changed |= separateByteIndex(inst, layout);
    return changed?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"constant-pointer-offsets",LLVM_VERSION_STRING,[](PassBuilder &builder) {
    builder.registerPipelineParsingCallback([](StringRef name,FunctionPassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
      if (name!="ebpfos-constant-pointer-offsets") return false;
      passes.addPass(ConstantPointerOffsets());return true;
    });
  }};
}
