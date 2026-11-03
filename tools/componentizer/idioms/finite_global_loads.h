// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_instance_expression.h"
#include "bounded_writer_offsets.h"
#include "../native_set/program_storage.h"
#include <optional>
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
// A source guard or the index's actual bits can bound an immutable lookup.
// This is a local address proof, not an invariant about a mutable field.
inline bool boundedConstantArrayIndex(llvm::Value *index,uint64_t count,
                                     llvm::LoadInst &load) {
  using namespace llvm;
  if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)
    return false;
  const auto &layout=load.getModule()->getDataLayout();
  auto known=computeKnownBits(index,layout,0,nullptr,&load);
  if(known.isNonNegative() && known.getMaxValue().zextOrTrunc(64).ult(count))return true;
  auto range=writerIndexRange(index,load);
  return !range.isEmptySet() && !range.isFullSet() && !range.getSignedMin().isNegative() &&
      range.getSignedMax().zextOrTrunc(64).ult(count);
}
// A fixed scalar field of the actual array allocation, with a row address
// whose modular arithmetic cannot reach a different field.
struct FiniteGlobalRead {
  llvm::LoadInst *load;
  llvm::GlobalVariable *global;
  llvm::ArrayType *array;
  llvm::WeakTrackingVH index;
  uint64_t stride;
  llvm::SmallVector<llvm::Constant *, 4> members;
  llvm::AllocaInst *stack = nullptr;
};
inline std::optional<FiniteGlobalRead> finiteGlobalRead(llvm::LoadInst &read,
                                                     bool local = false,
                                                     bool pointerFields = false,
                                                     bool immutablePool = false) {
  using namespace llvm;
  auto *load = &read;
  const auto &layout = load->getModule()->getDataLayout();
  // Pointer matching is opt-in for immutable initializer projection. Mutable
  // and stack read lowering keep their existing scalar-only access domain.
  bool pointer = pointerFields && load->getType()->isPointerTy() &&
      !load->getType()->getPointerAddressSpace() &&
      layout.getPointerSizeInBits(0)==64 && !layout.isNonIntegralAddressSpace(0);
  if (load->isVolatile() || load->isAtomic() || load->getPointerAddressSpace() ||
      (!load->getType()->isIntegerTy() && !pointer)) return std::nullopt;
  unsigned bits = pointer ? 64 : load->getType()->getIntegerBitWidth();
  if (bits < 8 || bits > 64 || !isPowerOf2_32(bits)) return std::nullopt;
  auto *address = dyn_cast<GEPOperator>(load->getPointerOperand());
  if (!address || address->getNumIndices() < 2) return std::nullopt;
  auto *global = dyn_cast<GlobalVariable>(address->getPointerOperand());
  auto *stack = local ? dyn_cast<AllocaInst>(address->getPointerOperand()) : nullptr;
  Type *stackType = stack ? stack->getAllocatedType() : nullptr;
  // A source array may be the sole field of one or more private records.
  // Unwrap only zero-offset fields that cover the entire allocation, so a
  // non-inbounds index cannot select a neighboring field or padding byte.
  for (unsigned depth = 0; stackType && depth < 16; ++depth) {
    auto *record = dyn_cast<StructType>(stackType);
    if (!record || record->isOpaque() || record->getNumElements() != 1) break;
    Type *field = record->getElementType(0);
    auto outerSize = layout.getTypeAllocSize(record);
    auto innerSize = layout.getTypeAllocSize(field);
    if (outerSize.isScalable() || innerSize.isScalable() ||
        outerSize != innerSize || layout.getStructLayout(record)->getElementOffset(0))
      break;
    stackType = field;
  }
  auto *array = stack ? dyn_cast_or_null<ArrayType>(stackType) :
      !local && global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
  auto *first = dyn_cast<ConstantInt>(address->getOperand(1));
  Value *index = address->getOperand(2);
  Type *cell = address->getResultElementType();
  // An opaque pointer to a row can read its first scalar field without
  // spelling the trailing zero indices. Require that exact field type.
  for (unsigned depth = 0; depth < 16 && cell != load->getType(); ++depth) {
    if (auto *nested = dyn_cast<ArrayType>(cell)) {
      if (!nested->getNumElements()) break;
      cell = nested->getElementType();
    } else if (auto *record = dyn_cast<StructType>(cell)) {
      if (record->isOpaque() || !record->getNumElements()) break;
      cell = record->getElementType(0);
    } else break;
  }
  if (!array || cell != load->getType() ||
      address->getSourceElementType() != array || !first || !first->isZero() ||
      (local ? !stack || !stack->isStaticAlloca() ||
          !isa<ConstantInt>(stack->getArraySize()) ||
          !cast<ConstantInt>(stack->getArraySize())->isOne() :
          !global || !global->hasDefinitiveInitializer() || global->isThreadLocal()) ||
      address->getPointerAddressSpace() ||
      !array->getNumElements() ||
      isa<Constant>(index) || !index->getType()->isIntegerTy() ||
      index->getType()->getIntegerBitWidth() > 64) return std::nullopt;
  // Large immutable scalar fields use a compiler literal pool, not one
  // branch per source row. Keep the old limit for pointers and real loads.
  if(array->getNumElements()>32 &&
      (!immutablePool || local || pointer || !global->isConstant() ||
       array->getNumElements()>2048 ||
       !boundedConstantArrayIndex(index,array->getNumElements(),read)))return std::nullopt;
  auto width = layout.getTypeAllocSize(load->getType());
  auto stride = layout.getTypeAllocSize(array->getElementType());
  if (width.isScalable() || width.getFixedValue() != bits / 8 ||
      stride.isScalable() || !stride.getFixedValue()) return std::nullopt;
  SmallVector<Constant *, 4> members;
  bool fixedMembers = true;
  for (unsigned i = 3; i < address->getNumOperands(); ++i) {
    auto *member = dyn_cast<ConstantInt>(address->getOperand(i));
    if (!member) { fixedMembers = false; break; }
    members.push_back(member);
  }
  if (!fixedMembers) return std::nullopt;
  MapVector<Value *, APInt> terms;
  APInt offset(64, 0);
  if (!address->collectOffset(layout, 64, terms, offset) || terms.size() != 1 ||
      terms.begin()->first != index || terms.begin()->second != stride.getFixedValue() ||
      offset.getZExtValue() > stride.getFixedValue() ||
      width.getFixedValue() > stride.getFixedValue() - offset.getZExtValue()) return std::nullopt;
  auto known = computeKnownBits(index, layout, 0, nullptr, load);
  // A non-power-of-two record stride can wrap onto another field. Only
  // select rows when the complete unsigned byte offset cannot wrap.
  if (!isPowerOf2_64(stride.getFixedValue())) {
    APInt maximum = known.getMaxValue().zextOrTrunc(128);
    bool bounded = known.isNonNegative() &&
        (maximum * stride.getFixedValue() + offset.zext(128)).getActiveBits() <= 64;
    // Existing source guards can bound a mutable record-table index even
    // when its producer has no useful known bits. Use the original guarded
    // range only to prove the same no-wrap condition; do not clamp the index
    // or turn this local fact into a field invariant.
    if (!bounded) {
      auto range = writerIndexRange(index, *load);
      if (range.isEmptySet() || range.isFullSet() ||
          range.getSignedMin().isNegative()) return std::nullopt;
      maximum = range.getSignedMax().zextOrTrunc(128);
      if ((maximum * stride.getFixedValue() + offset.zext(128)).getActiveBits() > 64)
        return std::nullopt;
    }
  }
  return FiniteGlobalRead{load, global, array, index, stride.getFixedValue(), members, stack};
}
// Keep mutable array reads as real loads, with constant source addresses in
// separate blocks. Shared storage, writers and load metadata stay intact.
inline unsigned lowerFiniteArrayLoads(llvm::Function &function, bool local) {
  using namespace llvm;
  const auto &layout = function.getParent()->getDataLayout();
  // Keep the original CPU-selection expression until native storage binding
  // can check its actual template and read-only offset array. Expanding this
  // load into scalar table choices first loses that producer. This grants no
  // index, lifetime or pointer fact; the existing consumer still checks them.
  SmallPtrSet<LoadInst *,32> instanceOffsets;
  if(!local)if(auto *offsets=function.getParent()->getGlobalVariable("__per_cpu_offset",true))
    for(Instruction &instruction:instructions(function))
      if(auto *address=dyn_cast<IntToPtrInst>(&instruction))
        if(auto source=cpuInstanceExpression(*address,offsets)) {
          SmallVector<Value *,8> pending{source->offset};
          SmallPtrSet<Value *,32> seen;
          while(!pending.empty()) {
            Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
            if(auto *load=dyn_cast<LoadInst>(value))instanceOffsets.insert(load);
            else if(auto *phi=dyn_cast<PHINode>(value))
              for(Value *incoming:phi->incoming_values())pending.push_back(incoming);
            else if(auto *choice=dyn_cast<SelectInst>(value)) {
              pending.push_back(choice->getTrueValue());pending.push_back(choice->getFalseValue());
            }
          }
        }
  SmallVector<FiniteGlobalRead, 8> plans;
  for (Instruction &instruction : instructions(function)) {
    auto *load = dyn_cast<LoadInst>(&instruction);
    if(instanceOffsets.contains(load))continue;
    auto plan = load ? finiteGlobalRead(*load, local) : std::nullopt;
    if (!plan || (!local && plan->global->isConstant())) continue;
    auto known = computeKnownBits(plan->index, layout, 0, nullptr, load);
    // A bounded private-map load already has a verifier-visible allocation.
    // Real kernel storage is a typed symbol: a finite range still cannot
    // authorize its variable BTF offset. Keep real loads at constant source
    // addresses for these tables too, including already-bounded indices.
    if (!local && isProgramStorage(*plan->global) && known.isNonNegative() &&
        known.getMaxValue().zextOrTrunc(64).ult(plan->array->getNumElements())) continue;
    plans.push_back(*plan);
  }
  for (const FiniteGlobalRead &plan : plans) {
    auto *load = plan.load;
    IRBuilder<> builder(load);
    builder.SetCurrentDebugLocation(load->getDebugLoc());
    // LLVM GEP sign-extends each index, then multiplies modulo the pointer
    // index width. Non-inbounds indices can wrap onto a defined source cell.
    Value *index = builder.CreateSExtOrTrunc(plan.index, builder.getInt64Ty());
    if (isPowerOf2_64(plan.stride))
      index = builder.CreateAnd(index, ConstantInt::get(function.getContext(),
          APInt::getLowBitsSet(64, 64 - Log2_64(plan.stride))), "array.cell.index");
    BasicBlock *before = load->getParent();
    BasicBlock *after = before->splitBasicBlock(load, "array.read.result");
    before->getTerminator()->eraseFromParent();
    auto *phi = PHINode::Create(load->getType(), plan.array->getNumElements(),
        "array.read.value", &*after->begin());
    phi->setDebugLoc(load->getDebugLoc());
    auto *zero = BasicBlock::Create(function.getContext(), "array.read.cell", &function, after);
    builder.SetInsertPoint(before);
    auto *dispatch = builder.CreateSwitch(index, zero, plan.array->getNumElements() - 1);
    for (unsigned i = 0; i < plan.array->getNumElements(); ++i) {
      auto *cell = i ? BasicBlock::Create(function.getContext(), "array.read.cell", &function, after) : zero;
      if (i) dispatch->addCase(builder.getInt64(i), cell);
      auto *read = cast<LoadInst>(load->clone());
      SmallVector<Constant *, 8> indices{builder.getInt64(0), builder.getInt64(i)};
      indices.append(plan.members);
      builder.SetInsertPoint(cell);
      Value *allocation = plan.stack ? static_cast<Value *>(plan.stack) : plan.global;
      SmallVector<Value *, 8> field(indices.begin(), indices.end());
      read->setOperand(0, builder.CreateGEP(plan.array, allocation, field));
      builder.Insert(read, "array.read");
      builder.CreateBr(after);
      phi->addIncoming(read, cell);
    }
    // Out-of-allocation source loads are undefined. The default reads an
    // existing cell; every defined source address retains its exact load.
    auto *oldAddress = dyn_cast<Instruction>(load->getPointerOperand());
    load->replaceAllUsesWith(phi);
    load->eraseFromParent();
    if (oldAddress) RecursivelyDeleteTriviallyDeadInstructions(oldAddress);
  }
  return plans.size();
}
// Select a real pointer cell inside a complete mutable global record. The
// declared array can be only a prefix of that allocation: keep every byte
// position reachable in the complete object, including later fields. Neither
// an array bound nor a loaded pointer's type supplies an allocation fact.
inline unsigned lowerFiniteRecordPointerLoads(llvm::Function &function) {
  using namespace llvm;
  const auto &layout=function.getParent()->getDataLayout();
  if(layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return 0;
  struct Plan {
    LoadInst *load;GlobalVariable *global;Value *index;
    uint64_t displacement,stride,first,count;
  };
  SmallVector<Plan,8> plans;
  for(Instruction &instruction:instructions(function)) {
    auto *load=dyn_cast<LoadInst>(&instruction);
    if(!load || !load->getType()->isPointerTy() || load->isAtomic() ||
        load->getType()->getPointerAddressSpace() || load->getPointerAddressSpace())continue;
    Value *base=load->getPointerOperand();APInt displacement(64,0);
    MapVector<Value *,APInt> terms;unsigned depth=0;bool valid=true;
    while(auto *gep=dyn_cast<GEPOperator>(base)) {
      APInt delta(64,0);MapVector<Value *,APInt> part;
      if(++depth>32 || gep->getPointerAddressSpace() ||
          !gep->collectOffset(layout,64,part,delta)) {valid=false;break;}
      displacement+=delta;
      for(auto &[index,scale]:part) {
        auto [found,inserted]=terms.try_emplace(index,APInt(64,0));
        found->second+=scale;
      }
      base=gep->getPointerOperand();
    }
    auto *global=dyn_cast<GlobalVariable>(base);
    if(!valid || !depth || !global || global->isConstant() ||
        !global->hasDefinitiveInitializer() || global->isThreadLocal() ||
        global->getAddressSpace() || global->getSection().contains("percpu") ||
        !global->getValueType()->isStructTy() || terms.size()!=1)continue;
    auto [index,scale]=*terms.begin();
    // A byte GEP can retain its source word scaling as ordinary i64
    // arithmetic. Factor only full-width operations, whose modular domain
    // is the same as the GEP; a narrow multiply/shift cannot be moved across
    // its subsequent extension.
    for(unsigned step=0;step<16 && index->getType()->isIntegerTy(64);++step) {
      auto *binary=dyn_cast<BinaryOperator>(index);if(!binary)break;
      Value *input=binary->getOperand(0);
      auto *amount=dyn_cast<ConstantInt>(binary->getOperand(1));
      if(binary->getOpcode()==Instruction::Mul && !amount) {
        amount=dyn_cast<ConstantInt>(input);input=binary->getOperand(1);
      }
      if(!amount)break;
      if(binary->getOpcode()==Instruction::Shl && amount->getZExtValue()<64)
        scale=scale.shl(amount->getZExtValue());
      else if(binary->getOpcode()==Instruction::Mul)scale*=amount->getValue();
      else break;
      index=input;
    }
    if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64 ||
        isa<Constant>(index) || scale.isNegative() || !scale.isPowerOf2())continue;
    uint64_t stride=scale.getZExtValue();
    auto allocation=layout.getTypeAllocSize(global->getValueType());
    uint64_t first=displacement.getZExtValue()&(stride-1);
    if(allocation.isScalable() || allocation.getFixedValue()<8 ||
        first>allocation.getFixedValue()-8)continue;
    uint64_t count=(allocation.getFixedValue()-8-first)/stride+1;
    if(count>32)continue;
    plans.push_back({load,global,index,displacement.getZExtValue(),stride,first,count});
  }
  for(auto plan:plans) {
    auto *load=plan.load;IRBuilder<> builder(load);
    builder.SetCurrentDebugLocation(load->getDebugLoc());
    unsigned shift=Log2_64(plan.stride);
    // GEP sign-extends an index, then computes its byte offset modulo the
    // pointer index width. Preserve wrapped and negative source positions.
    Value *index=builder.CreateSExtOrTrunc(plan.index,builder.getInt64Ty());
    if(shift)index=builder.CreateAnd(index,ConstantInt::get(function.getContext(),
        APInt::getLowBitsSet(64,64-shift)),"record.cell.index");
    auto *before=load->getParent();auto *after=before->splitBasicBlock(load,"record.read.result");
    before->getTerminator()->eraseFromParent();
    auto *phi=PHINode::Create(load->getType(),plan.count,"record.read.pointer",&*after->begin());
    phi->setDebugLoc(load->getDebugLoc());
    auto *fallback=BasicBlock::Create(function.getContext(),"record.read.cell",&function,after);
    builder.SetInsertPoint(before);auto *dispatch=builder.CreateSwitch(index,fallback,plan.count-1);
    for(uint64_t i=0;i<plan.count;++i) {
      uint64_t offset=plan.first+i*plan.stride;
      auto *cell=i?BasicBlock::Create(function.getContext(),"record.read.cell",&function,after):fallback;
      APInt sourceIndex=(APInt(64,offset)-APInt(64,plan.displacement)).lshr(shift);
      if(i)dispatch->addCase(ConstantInt::get(function.getContext(),sourceIndex),cell);
      builder.SetInsertPoint(cell);auto *read=cast<LoadInst>(load->clone());
      read->setOperand(0,builder.CreateGEP(builder.getInt8Ty(),plan.global,builder.getInt64(offset)));
      builder.Insert(read,"record.read");builder.CreateBr(after);phi->addIncoming(read,cell);
    }
    // All defined source reads select their exact address. Only a read
    // outside the complete allocation takes an otherwise arbitrary default.
    auto *oldAddress=dyn_cast<Instruction>(load->getPointerOperand());
    load->replaceAllUsesWith(phi);load->eraseFromParent();
    if(oldAddress)RecursivelyDeleteTriviallyDeadInstructions(oldAddress);
    errs()<<"finite_record_pointer_load "<<function.getName()<<" cells="<<plan.count<<'\n';
  }
  return plans.size();
}
inline unsigned lowerFiniteGlobalLoads(llvm::Function &function) {
  unsigned records=lowerFiniteRecordPointerLoads(function);
  return records+lowerFiniteArrayLoads(function, false);
}
// LLVM can select OR(frame-address, scaled-index) for an aligned stack
// array, even with an already bounded index. Stock BPF forbids pointer OR.
// Keep the original selected load in its own constant-address block instead;
// never speculate reads of other, potentially uninitialized stack cells.
inline unsigned lowerFiniteStackLoads(llvm::Function &function) {
  return lowerFiniteArrayLoads(function, true);
}
}
