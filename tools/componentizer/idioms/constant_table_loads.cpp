// SPDX-License-Identifier: GPL-2.0-only
// Select the actual contents of small immutable tables, retaining pointer roots.
#include "constant_record_tables.h"
#include "constant_copy_bytes.h"
#include "finite_global_loads.h"
#include "../native_set/program_storage.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/Utils/Local.h"
#include <optional>
using namespace llvm;
namespace {
// Only existing data addresses (or NULL) carry a pointer result. Function
// tables belong to call-target lowering; integer-to-pointer constants cannot
// establish data provenance here.
bool dataPointer(Constant *value, SmallPtrSetImpl<Constant *> &seen) {
  if (!seen.insert(value).second) return false;
  if (isa<ConstantPointerNull>(value) || isa<GlobalVariable>(value)) return true;
  if (auto *alias = dyn_cast<GlobalAlias>(value))
    return dataPointer(alias->getAliasee(), seen);
  auto *expression = dyn_cast<ConstantExpr>(value);
  return expression && (expression->getOpcode() == Instruction::GetElementPtr ||
      expression->getOpcode() == Instruction::BitCast) &&
      dataPointer(cast<Constant>(expression->getOperand(0)), seen);
}
struct Table {
  Value *index;
  uint64_t stride;
  SmallVector<Constant *, 32> values;
  SmallVector<bool, 32> reachable;
  SmallVector<std::pair<WeakTrackingVH, uint64_t>, 4> terms;
  bool nested = false;
  uint64_t offset = 0;

  // Expose the unsigned maximum to the verifier even when the cell feeds
  // another index. The remainder is an identity on all initialized cells.
  Value *boundCell(IRBuilder<> &builder, Value *cell) const {
    APInt maximum(cell->getType()->getIntegerBitWidth(), 0);
    for (Constant *value : values) {
      const APInt &bits = cast<ConstantInt>(value)->getValue();
      if (bits.ugt(maximum)) maximum = bits;
    }
    if (maximum.isZero()) return ConstantInt::get(cell->getType(), 0);
    if (maximum.isAllOnes()) return cell;
    return builder.CreateURem(cell, ConstantInt::get(builder.getContext(), maximum + 1),
                              "table.cell.bounded");
  }
};
// Project one exact data field, rather than flattening the other fields or
// padding of a record. The shared matcher preserves defined modular addresses.
std::optional<Table> fieldTable(LoadInst &load) {
  auto read = ebpfos::finiteGlobalRead(load, false, true, true);
  if (!read || !read->global->isConstant()) return std::nullopt;
  Table result{nullptr, isPowerOf2_64(read->stride) ? read->stride : 1,
      {}, {}, {}, false};
  result.terms.emplace_back(read->index, 1);
  for (unsigned i = 0; i < read->array->getNumElements(); ++i) {
    Constant *value = read->global->getInitializer()->getAggregateElement(i);
    for (Constant *member : read->members) {
      const APInt &index = cast<ConstantInt>(member)->getValue();
      if (index.getActiveBits() > 32) return std::nullopt;
      value = value ? value->getAggregateElement(unsigned(index.getZExtValue())) : nullptr;
    }
    // LLVM may omit trailing zero indices for a load of the first field.
    for (unsigned depth = 0; value && depth < 16 && value->getType() != load.getType(); ++depth)
      value = value->getAggregateElement(0u);
    if (!value || value->getType() != load.getType()) return std::nullopt;
    SmallPtrSet<Constant *, 8> seen;
    // Only the immutable cell's actual initialized data addresses (or NULL)
    // may replace a read. The referenced objects retain their own native
    // symbol, type, bounds and mutability checks; no field trust is asserted.
    if (load.getType()->isPointerTy() ? !dataPointer(value, seen) :
        !isa<ConstantInt>(value)) return std::nullopt;
    result.values.push_back(value);
    result.reachable.push_back(true);
  }
  return result;
}
// A row cursor and its final field GEP can remain separate LLVM values.
// Recover their complete modular offset, and project only exact initialized
// fields. Power-of-two row strides preserve the field under pointer wrapping.
std::optional<Table> chainedFieldTable(LoadInst &load,const DataLayout &layout) {
  Type *type=load.getType();bool pointer=type->isPointerTy() &&
      !type->getPointerAddressSpace() && !layout.isNonIntegralPointerType(type);
  if(load.isAtomic() || load.isVolatile() || load.getPointerAddressSpace() ||
      (!pointer && !(type->isIntegerTy(8)||type->isIntegerTy(16)||
          type->isIntegerTy(32)||type->isIntegerTy(64))))return std::nullopt;
  Value *base=load.getPointerOperand();APInt offset(64,0);
  MapVector<Value *,APInt> terms;unsigned depth=0;
  while(auto *gep=dyn_cast<GEPOperator>(base)) {
    APInt part(64,0);MapVector<Value *,APInt> variables;
    if(++depth>32 || gep->getPointerAddressSpace() ||
        !gep->collectOffset(layout,64,variables,part))return std::nullopt;
    offset+=part;
    for(auto &[index,scale]:variables) {
      auto [it,inserted]=terms.try_emplace(index,APInt(64,0));it->second+=scale;
    }
    base=gep->getPointerOperand();
  }
  auto *global=dyn_cast<GlobalVariable>(base);
  auto *array=global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
  if(depth<2 || !array || !global->isConstant() ||
      !global->hasDefinitiveInitializer() || global->isThreadLocal() ||
      global->getAddressSpace() || !array->getNumElements() ||
      array->getNumElements()>32 || terms.empty())return std::nullopt;
  auto bytes=layout.getTypeAllocSize(array->getElementType());
  if(bytes.isScalable() || !isPowerOf2_64(bytes.getFixedValue()))return std::nullopt;
  uint64_t stride=bytes.getFixedValue(),field=offset.getZExtValue()&(stride-1);
  unsigned shift=Log2_64(stride);
  Table result{nullptr,stride,{},{},{},false};
  result.offset=offset.lshr(shift).getZExtValue();
  for(auto &[index,scale]:terms) {
    if((scale & APInt(64,stride-1))!=0)return std::nullopt;
    if(!scale.isZero())result.terms.emplace_back(index,scale.lshr(shift).getZExtValue());
  }
  if(result.terms.empty())return std::nullopt;
  auto exactField=[&](auto &&self,Constant *value,uint64_t position,unsigned nesting)->Constant * {
    if(!value || nesting>32)return nullptr;
    Type *cell=value->getType();
    if(cell==type && !position)return value;
    if(auto *record=dyn_cast<StructType>(cell)) {
      if(record->isOpaque())return nullptr;
      const auto *members=layout.getStructLayout(record);
      for(unsigned i=0;i<record->getNumElements();++i) {
        auto width=layout.getTypeAllocSize(record->getElementType(i));
        uint64_t start=members->getElementOffset(i);
        if(!width.isScalable() && position>=start && position-start<width.getFixedValue())
          return self(self,value->getAggregateElement(i),position-start,nesting+1);
      }
    } else if(auto *nested=dyn_cast<ArrayType>(cell)) {
      auto width=layout.getTypeAllocSize(nested->getElementType());
      if(!width.isScalable() && width.getFixedValue() &&
          position/width.getFixedValue()<nested->getNumElements())
        return self(self,value->getAggregateElement(unsigned(position/width.getFixedValue())),
            position%width.getFixedValue(),nesting+1);
    }
    return nullptr; // Padding, partial fields and representation reads remain loads.
  };
  for(unsigned row=0;row<array->getNumElements();++row) {
    Constant *value=exactField(exactField,global->getInitializer()->getAggregateElement(row),field,0);
    SmallPtrSet<Constant *,8> seen;
    if(!value || (pointer ? !dataPointer(value,seen) : !isa<ConstantInt>(value)))return std::nullopt;
    result.values.push_back(value);result.reachable.push_back(true);
  }
  return result;
}
// A row or record address can be formed separately from the final cell
// address. Recover the complete byte offset, rather than interpreting the
// last GEP's spelling as a new allocation. Dense homogeneous scalar storage
// is folded here; padding and mixed fields keep their source loads.
std::optional<Table> storageTable(LoadInst &load, const DataLayout &layout) {
  Type *scalar = load.getType();
  bool pointer = scalar->isPointerTy() && scalar->getPointerAddressSpace() == 0;
  if ((!pointer && (!scalar->isIntegerTy() || scalar->getIntegerBitWidth() > 64)) ||
      load.isVolatile() || load.isAtomic() || load.getPointerAddressSpace())
    return std::nullopt;
  auto bytes = layout.getTypeAllocSize(scalar);
  if (bytes.isScalable() || !isPowerOf2_64(bytes.getFixedValue()) ||
      bytes.getFixedValue() > 8) return std::nullopt;
  uint64_t stride = bytes.getFixedValue();
  APInt constant(64, 0);
  MapVector<Value *, APInt> variables;
  Value *base = load.getPointerOperand();
  unsigned depth = 0;
  while (auto *gep = dyn_cast<GEPOperator>(base)) {
    if (++depth > 32 || gep->getPointerAddressSpace()) return std::nullopt;
    APInt offset(64, 0);
    MapVector<Value *, APInt> terms;
    if (!gep->collectOffset(layout, 64, terms, offset)) return std::nullopt;
    constant += offset;
    for (auto &[index, scale] : terms) {
      auto [found, inserted] = variables.try_emplace(index, APInt(64, 0));
      found->second += scale;
    }
    base = gep->getPointerOperand();
  }
  auto *global = dyn_cast<GlobalVariable>(base);
  if (!depth || !global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
      global->isThreadLocal() || global->getAddressSpace()) return std::nullopt;
  // A source declaration may spell an unsized [0 x T] view while the linked
  // GlobalVariable has the complete allocation. collectOffset above preserves
  // that view's exact modular byte arithmetic; flatten below checks the real
  // initialized storage, including every field offset and any padding.
  Table result{nullptr, stride, {}, {}, {}, false};
  unsigned cells = !pointer && isPowerOf2_64(scalar->getIntegerBitWidth()) ?
      64 / scalar->getIntegerBitWidth() : 1;
  // LLVM can merge a nested array's nonzero prefix and zero suffix into a
  // packed record. Give that exact dense pointer storage the same 128-cell
  // limit and equal-cell sharing as the nested-array matcher below.
  unsigned limit = pointer ? 128 : 32 * cells;
  result.nested = pointer;
  // A structural check ties every flattened cell to its actual LLVM storage
  // offset. No padding, partial loads, mixed fields or byte reinterpretation.
  auto flatten = [&](auto &&self, Constant *value, unsigned nesting) -> bool {
    if (!value || nesting > 32 || result.values.size() >= limit) return false;
    Type *type = value->getType();
    if (type == scalar) {
      SmallPtrSet<Constant *, 8> seen;
      if (pointer ? !dataPointer(value, seen) : !isa<ConstantInt>(value)) return false;
      result.values.push_back(value); result.reachable.push_back(true); return true;
    }
    auto *array = dyn_cast<ArrayType>(type);
    auto *record = dyn_cast<StructType>(type);
    if ((!array && !record) || (record && record->isOpaque())) return false;
    uint64_t count = array ? array->getNumElements() : record->getNumElements();
    if (!count || count > limit) return false;
    uint64_t begin = result.values.size();
    const StructLayout *fields = record ? layout.getStructLayout(record) : nullptr;
    for (unsigned i = 0; i < count; ++i) {
      if (fields && fields->getElementOffset(i) != (result.values.size() - begin) * stride)
        return false;
      if (!self(self, value->getAggregateElement(i), nesting + 1)) return false;
    }
    auto extent = layout.getTypeAllocSize(type);
    return !extent.isScalable() && extent.getFixedValue() ==
        (result.values.size() - begin) * stride;
  };
  if (!flatten(flatten, global->getInitializer(), 0)) return std::nullopt;
  unsigned shift = Log2_64(stride);
  if (!(constant & APInt(64, stride - 1)).isZero()) return std::nullopt;
  result.offset = constant.lshr(shift).getZExtValue();
  for (auto &[index, scale] : variables) {
    if (!(scale & APInt(64, stride - 1)).isZero()) return std::nullopt;
    if (!scale.isZero()) result.terms.emplace_back(index, scale.lshr(shift).getZExtValue());
  }
  return result;
}
std::optional<Table> table(LoadInst &load, const DataLayout &layout) {
  if (load.isVolatile() || load.isAtomic() || load.getPointerAddressSpace() != 0)
    return std::nullopt;
  auto *address = dyn_cast<GEPOperator>(load.getPointerOperand());
  if (!address || address->getNumIndices() < 2) return std::nullopt;
  auto *global = dyn_cast<GlobalVariable>(address->getPointerOperand());
  auto *array = global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
  auto *first = dyn_cast<ConstantInt>(address->getOperand(1));
  if (!array || !global->isConstant() || !global->hasDefinitiveInitializer() ||
      global->isThreadLocal() || global->getAddressSpace() != 0 ||
      address->getSourceElementType() != array || !first || !first->isZero() ||
      !array->getNumElements()) return std::nullopt;
  auto *type = load.getType();
  if (!((type->isIntegerTy() && type->getIntegerBitWidth() <= 64) ||
        (type->isPointerTy() && type->getPointerAddressSpace() == 0))) return std::nullopt;
  // Flatten only arrays of the exact loaded scalar type. A load at a row
  // address reads its first scalar cell; it need not spell trailing zeroes.
  SmallVector<ArrayType *, 4> dimensions;
  Type *leaf = array;
  uint64_t count = 1;
  while (auto *dimension = dyn_cast<ArrayType>(leaf)) {
    if (!dimension->getNumElements() || dimension->getNumElements() > 2048 / count)
      return std::nullopt;
    count *= dimension->getNumElements();
    dimensions.push_back(dimension);
    leaf = dimension->getElementType();
  }
  if (leaf != type || address->getNumIndices() > dimensions.size() + 1)
    return std::nullopt;
  // Scalar words keep their existing budget. Nested pointer tables have at
  // most 128 cells, with adjacent equal cells sharing one branch. All results
  // remain original constant data addresses; no memory contract is introduced.
  unsigned cells = type->isIntegerTy() && isPowerOf2_64(type->getIntegerBitWidth()) ?
      64 / type->getIntegerBitWidth() : 1;
  bool nested = dimensions.size() > 1;
  unsigned limit = nested && type->isPointerTy() ? 128 : 32;
  if (divideCeil(count, uint64_t(cells)) > limit &&
      (!type->isIntegerTy() || !isPowerOf2_32(type->getIntegerBitWidth()) ||
       type->getIntegerBitWidth()<8 || dimensions.size()!=1 ||
       !ebpfos::boundedConstantArrayIndex(address->getOperand(2),count,load)))
    return std::nullopt;
  auto stride = layout.getTypeAllocSize(type);
  if (stride.isScalable() || !isPowerOf2_64(stride.getFixedValue()) ||
      stride.getFixedValue() > 8) return std::nullopt;
  Table result{nullptr, stride.getFixedValue(), {}, {}, {}, nested};
  uint64_t scale = count;
  for (unsigned i = 0; i < address->getNumIndices() - 1; ++i) {
    scale /= dimensions[i]->getNumElements();
    result.terms.emplace_back(address->getOperand(i + 2), scale);
  }
  if (result.terms.size() == 1 && result.terms[0].second == 1)
    result.index = result.terms[0].first;
  for (unsigned i = 0; i < count; ++i) {
    Constant *value = global->getInitializer();
    uint64_t remaining = i, divisor = count;
    for (ArrayType *dimension : dimensions) {
      divisor /= dimension->getNumElements();
      value = value ? value->getAggregateElement(unsigned(remaining / divisor)) : nullptr;
      remaining %= divisor;
    }
    if (!value || value->getType() != type ||
        (type->isIntegerTy() && !isa<ConstantInt>(value))) return std::nullopt;
    if (type->isPointerTy()) {
      SmallPtrSet<Constant *, 8> seen;
      if (!dataPointer(value, seen)) return std::nullopt;
    }
    result.values.push_back(value);
    result.reachable.push_back(true);
  }
  // Source optimization can replace a NULL test with an index test. Keep
  // those dominating facts when selecting pointers, rather than asking the
  // verifier to recover them across changes in scalar width. An index wider
  // than the GEP multiplication period can wrap onto an element: do not
  // discard such an alternative from a comparison with the unwrapped index.
  Value *key = result.index;
  // Multi-index address arithmetic is normalized as one modular byte offset.
  // Do not assume each separate source index stays inside its row.
  if (!key) return result;
  bool signedIndex = true; // GEP sign-extends its index.
  if (auto *extend = dyn_cast<CastInst>(key)) {
    if (isa<ZExtInst>(extend) || isa<SExtInst>(extend)) {
      signedIndex = isa<SExtInst>(extend);
      key = extend->getOperand(0);
    }
  }
  unsigned width = key->getType()->getIntegerBitWidth();
  unsigned period = 64 - Log2_64(result.stride);
  if (width <= period)
    for (unsigned i = 0; i < result.values.size(); ++i) {
      if (!isUIntN(width - unsigned(signedIndex), i)) {
        result.reachable[i] = false;
        continue;
      }
      auto implied = isImpliedByDomCondition(CmpInst::ICMP_EQ, key,
          ConstantInt::get(key->getType(), i), &load, layout);
      if (implied && !*implied) result.reachable[i] = false;
    }
  return result;
}
// A select between two frozen allocations is a value choice, not a new
// allocation. Match both complete addresses before distributing the scalar
// read. The temporary loads are folded by this pass before any optimization
// can speculate an unselected dereference. Each arm uses its own allocation
// extent and the original modular GEP arithmetic; neither index is clamped.
unsigned distributeSelectedTables(Function &function, const DataLayout &layout) {
  SmallVector<LoadInst *, 8> candidates;
  for (Instruction &instruction : instructions(function))
    if (auto *load = dyn_cast<LoadInst>(&instruction);
        load && load->getType()->isIntegerTy() && !load->isVolatile() &&
        !load->isAtomic() && !load->getPointerAddressSpace())
      candidates.push_back(load);
  unsigned changed = 0;
  for (LoadInst *load : candidates) {
    SmallVector<GEPOperator *, 8> chain;
    Value *base = load->getPointerOperand();
    while (auto *gep = dyn_cast<GEPOperator>(base)) {
      if (chain.size() == 8 || gep->getPointerAddressSpace()) break;
      chain.push_back(gep); base = gep->getPointerOperand();
    }
    auto *choice = dyn_cast<SelectInst>(base);
    auto *phi = dyn_cast<PHINode>(base);
    // Constant incoming addresses need no predecessor-local computation.
    // Carry the original edge choice as a Boolean PHI, and fold both reads
    // at the original load. No memory read is speculated: both alternatives
    // must match complete immutable allocations before this is committed.
    bool phiChoice = phi && phi->getNumIncomingValues() == 2 &&
        isa<Constant>(phi->getIncomingValue(0)) &&
        isa<Constant>(phi->getIncomingValue(1));
    if (chain.empty() || (!choice && !phiChoice)) continue;
    SmallVector<Value *, 2> arms;
    if (choice) arms = {choice->getTrueValue(), choice->getFalseValue()};
    else arms = {phi->getIncomingValue(0), phi->getIncomingValue(1)};
    SmallVector<LoadInst *, 2> reads;
    bool matched = true;
    for (Value *arm : arms) {
      Value *address = arm;
      for (GEPOperator *gep : reverse(chain)) {
        SmallVector<Value *, 8> indices(gep->idx_begin(), gep->idx_end());
        auto *copy = GetElementPtrInst::Create(gep->getSourceElementType(), address,
            indices, "table.selected.address", load);
        copy->setIsInBounds(gep->isInBounds());
        if (auto *source = dyn_cast<Instruction>(gep)) copy->copyMetadata(*source);
        address = copy;
      }
      auto *read = cast<LoadInst>(load->clone());
      read->setOperand(0, address); read->insertBefore(load); reads.push_back(read);
      auto source = table(*read, layout);
      if (!source) source = storageTable(*read, layout);
      if (!source) source = fieldTable(*read);
      matched &= bool(source);
    }
    if (!matched) {
      for (LoadInst *read : reads) {
        auto *address = cast<Instruction>(read->getPointerOperand());
        read->eraseFromParent(); RecursivelyDeleteTriviallyDeadInstructions(address);
      }
      continue;
    }
    IRBuilder<> builder(load); builder.SetCurrentDebugLocation(load->getDebugLoc());
    Value *condition = choice ? choice->getCondition() : nullptr;
    if (phiChoice) {
      auto *edge = PHINode::Create(builder.getInt1Ty(), 2, "table.selected.edge", phi);
      edge->setDebugLoc(phi->getDebugLoc());
      edge->addIncoming(builder.getTrue(), phi->getIncomingBlock(0));
      edge->addIncoming(builder.getFalse(), phi->getIncomingBlock(1));
      condition = edge;
    }
    Value *value = builder.CreateSelect(condition, reads[0], reads[1],
        "table.selected.value");
    auto *address = cast<Instruction>(load->getPointerOperand());
    load->replaceAllUsesWith(value); load->eraseFromParent();
    RecursivelyDeleteTriviallyDeadInstructions(address);
    errs() << "constant_table_selected " << function.getName() << '\n';
    ++changed;
  }
  return changed;
}
struct ConstantTables : PassInfoMixin<ConstantTables> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    if (!Triple(module.getTargetTriple()).isBPF()) return PreservedAnalyses::all();
    const auto &layout = module.getDataLayout();
    if (layout.getPointerSizeInBits(0) != 64 || layout.getIndexSizeInBits(0) != 64 ||
        layout.isNonIntegralAddressSpace(0)) return PreservedAnalyses::all();
    unsigned pointers = 0, integers = 0, functions = 0, finiteReads = 0, byteCopies = 0;
    auto &functionAnalyses=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    for (Function &function : module) {
      if(function.isDeclaration())continue;
      unsigned copies = ebpfos::lowerConstantByteCopies(function);
      byteCopies += copies;
      unsigned records=ebpfos::lowerConstantRecordSentinels(function,functionAnalyses);
      if(records)functionAnalyses.invalidate(function,PreservedAnalyses::none());
      unsigned predicates=0;
      while(unsigned count=ebpfos::outlineConstantRecordPredicates(function,functionAnalyses)) {
        predicates+=count;
        functionAnalyses.invalidate(function,PreservedAnalyses::none());
      }
      records+=ebpfos::lowerConstantRecordTables(function,functionAnalyses);
      if(records)functionAnalyses.invalidate(function,PreservedAnalyses::none());
      integers+=records;
      unsigned choices=distributeSelectedTables(function,layout);
      SmallVector<std::pair<LoadInst *, Table>, 8> loads;
      for (Instruction &instruction : instructions(function))
        if (auto *load = dyn_cast<LoadInst>(&instruction))
          {
            if (auto *global=dyn_cast<GlobalVariable>(getUnderlyingObject(load->getPointerOperand()));
                global && ebpfos::isProgramStorage(*global))continue;
            auto source = table(*load, layout);
            if (!source) source = storageTable(*load, layout);
            if (!source) source = fieldTable(*load);
            if (!source) source = chainedFieldTable(*load,layout);
            if (source) loads.emplace_back(load, *source);
          }
      unsigned finite = ebpfos::lowerFiniteGlobalLoads(function);
      finiteReads += finite;
      bool changed = records!=0 || predicates!=0 || finite!=0 || choices!=0 || copies!=0;
      for (auto &[load, sourceValue] : loads) {
        Table *source = &sourceValue;
        // Character classes and flag tables often observe only whether a
        // constant mask is zero. Project that exact predicate before packing:
        // 256 byte values become four scalar bit words, with the same address
        // arithmetic and no inferred fact about the incoming address.
        ICmpInst *predicate=nullptr;
        Type *resultType=load->getType();
        if(load->getType()->isIntegerTy() && load->hasOneUse()) {
          Value *tested=load;ConstantInt *mask=nullptr;
          if(auto *operation=dyn_cast<BinaryOperator>(*load->user_begin());
              operation && operation->getOpcode()==Instruction::And && operation->hasOneUse()) {
            mask=dyn_cast<ConstantInt>(operation->getOperand(operation->getOperand(0)==load ? 1 : 0));
            if(mask)tested=operation;
          }
          if(tested->hasOneUse()) {
            auto *compare=dyn_cast<ICmpInst>(*tested->user_begin());
            auto *zero=compare ? dyn_cast<ConstantInt>(compare->getOperand(
                compare->getOperand(0)==tested ? 1 : 0)) : nullptr;
            if(compare && compare->isEquality() && zero && zero->isZero()) {
              predicate=compare;resultType=compare->getType();
              for(Constant *&value:source->values) {
                APInt bits=cast<ConstantInt>(value)->getValue();
                if(mask)bits &= mask->getValue();
                bool answer=compare->getPredicate()==CmpInst::ICMP_EQ ? bits.isZero() : !bits.isZero();
                value=ConstantInt::get(resultType,answer);
              }
            }
          }
        }
        IRBuilder<> builder(load); builder.SetCurrentDebugLocation(load->getDebugLoc());
        Value *index = builder.getInt64(source->offset);
        for (auto [term, scale] : source->terms)
          index = builder.CreateAdd(index, builder.CreateMul(
              builder.CreateSExtOrTrunc(term, builder.getInt64Ty()), builder.getInt64(scale)));
        // GEP multiplication wraps at the index width when it is not inbounds.
        // Huge indices can therefore name a real element. Normalize that
        // arithmetic, rather than assuming the source index is in range.
        auto mask = APInt::getLowBitsSet(64, 64 - Log2_64(source->stride));
        index = builder.CreateAnd(index, ConstantInt::get(module.getContext(), mask));
        // The actual GlobalVariable allocation, not merely the GEP's array
        // spelling, fixes the valid load locations. Other addresses cannot
        // legally dereference this LLVM object. Choosing an existing table
        // value there is an undefined-behavior refinement. Keep initializer
        // value facts (especially non-NULL) that earlier source optimization
        // may have used; introducing a new NULL can leave its old index-based
        // NULL test unable to refine the selected pointer.
        Constant *fallback = source->values.front();
        if (load->getType()->isPointerTy())
          for (Constant *value : source->values)
            if (!value->isNullValue()) {fallback = value; break;}
        Value *result = fallback;
        // For an already bounded integer lookup, keep a compact literal pool
        // instead of a long chain of scalar selects. These are compiler
        // constants, not a replacement allocation for the Linux variable:
        // other address users and the original allocation remain unchanged.
        bool literalPool=false;
        if (!predicate && load->getType()->isIntegerTy() &&
            isPowerOf2_32(load->getType()->getIntegerBitWidth()) &&
            load->getType()->getIntegerBitWidth()>=8 &&
            source->values.size()>8 && source->offset==0 &&
            source->terms.size()==1 && source->terms.front().second==1) {
          Value *key=source->terms.front().first;
          bool signedIndex=key->getType()->getIntegerBitWidth()<64;
          if (auto *extension=dyn_cast<CastInst>(key);
              extension && (isa<SExtInst>(extension) || isa<ZExtInst>(extension))) {
            signedIndex=isa<SExtInst>(extension);key=extension->getOperand(0);
          }
          bool sourceBounded=ebpfos::boundedConstantArrayIndex(
              source->terms.front().first,source->values.size(),*load);
          auto known=computeKnownBits(key,layout,0,nullptr,load);
          auto *limit=ConstantInt::get(key->getType(),source->values.size());
          bool bounded=sourceBounded || known.getMaxValue().getLimitedValue()<source->values.size() ||
              isImpliedByDomCondition(CmpInst::ICMP_ULT,key,limit,load,layout).value_or(false);
          if (!sourceBounded && signedIndex && !known.isNonNegative() &&
              !isUIntN(key->getType()->getIntegerBitWidth()-1,source->values.size()-1))
            bounded=false; // A narrow GEP index is sign-extended.
          // The packed selector already uses just the low bits for a
          // power-of-two table. Mask the normalized element index instead,
          // so the verifier can bound the pool access from the instructions.
          const auto count = source->values.size();
          const bool masked = !bounded && count > 32 && isPowerOf2_64(count);
          if (bounded || masked) {
            if (masked) index = builder.CreateAnd(index, builder.getInt64(count - 1));
            auto *type=ArrayType::get(load->getType(),count);
            auto *literal=ConstantArray::get(type,source->values);
            GlobalVariable *pool=nullptr;
            for (auto &candidate:module.globals())
              if (candidate.isConstant() && candidate.hasGlobalUnnamedAddr() &&
                  ebpfos::isProgramStorage(candidate) && candidate.getInitializer()==literal) {
                pool=&candidate;break;
              }
            if (!pool) {
              pool=new GlobalVariable(module,type,true,GlobalValue::PrivateLinkage,
                  literal,"__ebpfos_integer_constants");
              pool->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
              pool->setAlignment(Align(load->getType()->getIntegerBitWidth()/8));
              pool->setSection(".rodata");ebpfos::describeProgramStorage(*pool);
            }
            auto *address=builder.CreateGEP(type,pool,{builder.getInt64(0),index});
            result=builder.CreateAlignedLoad(load->getType(),address,pool->getAlign());
            if (masked) result = source->boundCell(builder, result);
            literalPool=true;++integers;
          }
        }
        if (!literalPool && load->getType()->isIntegerTy()) {
          if (source->values.size() > 32) {
            unsigned bits = resultType->getIntegerBitWidth(), cells = 64 / bits;
            SmallVector<Constant *, 32> words;
            for (unsigned begin = 0; begin < source->values.size(); begin += cells) {
              APInt packed(64, 0);
              for (unsigned lane = 0; lane < cells; ++lane) {
                auto *value = cast<ConstantInt>(begin + lane < source->values.size() ?
                    source->values[begin + lane] : fallback);
                packed |= value->getValue().zext(64).shl(lane * bits);
              }
              words.push_back(ConstantInt::get(module.getContext(), packed));
            }
            Value *wordIndex = builder.CreateLShr(index, Log2_64(cells), "table.word.index");
            Value *word = words.front();
            if (isPowerOf2_64(words.size())) {
              // A dense power-of-two word table needs only the low selector
              // bits for every defined source address. Express a scalar mux
              // with bit masks, avoiding a conditional jump for each word.
              // Values outside the initialized allocation remain undefined.
              SmallVector<Value *,32> level(words.begin(),words.end());
              for(unsigned bit=0;level.size()>1;++bit) {
                Value *laneBit=builder.CreateAnd(builder.CreateLShr(wordIndex,bit),builder.getInt64(1));
                Value *mask=builder.CreateNeg(laneBit,"table.word.mask");
                SmallVector<Value *,32> next;
                for(unsigned i=0;i<level.size();i+=2)
                  next.push_back(builder.CreateXor(level[i],builder.CreateAnd(
                      builder.CreateXor(level[i],level[i+1]),mask),"table.word.mux"));
                level=std::move(next);
              }
              word=level.front();
            } else {
              for (unsigned i = 1; i < words.size(); ++i)
                word = builder.CreateSelect(builder.CreateICmpEQ(wordIndex, builder.getInt64(i)),
                    words[i], word, "table.word");
            }
            Value *lane = builder.CreateAnd(index, builder.getInt64(cells - 1));
            Value *shift = builder.CreateShl(lane, Log2_64(bits));
            // The masked lane keeps the shift below 64. Packing uses logical
            // integer values, independent of the source target's byte order.
            result = builder.CreateTrunc(builder.CreateLShr(word, shift), resultType,
                "table.cell");
            result = source->boundCell(builder, result);
          } else {
            for (unsigned i = 0; i < source->values.size(); ++i) {
              if (!source->reachable[i]) continue;
              result = builder.CreateSelect(builder.CreateICmpEQ(index, builder.getInt64(i)),
                  source->values[i], result, "table.value");
            }
          }
          ++integers;
        } else if (!literalPool) {
          // Keep actual pointer alternatives in CFG/PHI form. A scalar
          // bit-mask implementation of a pointer select loses its capability.
          BasicBlock *before = load->getParent();
          BasicBlock *after = before->splitBasicBlock(load, "table.result");
          before->getTerminator()->eraseFromParent();
          auto *phi = PHINode::Create(load->getType(), source->values.size()+1,
              "table.pointer", &*after->begin());
          phi->setDebugLoc(load->getDebugLoc());
          BasicBlock *next = before;
          for (unsigned i = 0; i < source->values.size(); ++i) {
            if (!source->reachable[i]) continue;
            unsigned end = i + 1;
            if (source->nested) {
              if (source->values[i] == fallback) continue;
              while (end < source->values.size() && source->reachable[end] &&
                  source->values[end] == source->values[i]) ++end;
            }
            auto *yes = BasicBlock::Create(module.getContext(), "table.element", &function, after);
            auto *no = BasicBlock::Create(module.getContext(), "table.next", &function, after);
            builder.SetInsertPoint(next);
            Value *condition = end == i + 1 ? builder.CreateICmpEQ(index, builder.getInt64(i)) :
                builder.CreateICmpULT(builder.CreateSub(index, builder.getInt64(i)), builder.getInt64(end - i));
            builder.CreateCondBr(condition, yes, no);
            builder.SetInsertPoint(yes); builder.CreateBr(after);
            phi->addIncoming(source->values[i], yes); next = no;
            i = end - 1;
          }
          builder.SetInsertPoint(next); builder.CreateBr(after);
          phi->addIncoming(cast<Constant>(result), next); result = phi; ++pointers;
        }
        WeakTrackingVH oldAddress=dyn_cast<Instruction>(load->getPointerOperand());
        if(predicate) {
          predicate->replaceAllUsesWith(result);
          RecursivelyDeleteTriviallyDeadInstructions(predicate);
          errs()<<"constant_table_predicate "<<function.getName()<<'\n';
        } else {
          load->replaceAllUsesWith(result);load->eraseFromParent();
        }
        changed=true;
        if(auto *address=dyn_cast_or_null<Instruction>(oldAddress))
          RecursivelyDeleteTriviallyDeadInstructions(address);
      }
      functions += changed;
    }
    // Dead private pointer tables can contain data relocations the program
    // no longer needs. Ordinary IR dead-global elimination removes them;
    // visible storage and every remaining address use are preserved.
    if (functions) GlobalDCEPass().run(module, analyses);
    outs() << json::Value(json::Object{{"pointer_table_loads", pointers},
        {"integer_table_loads", integers}, {"finite_global_reads", finiteReads},
        {"constant_byte_copies", byteCopies},
        {"functions", functions}}) << '\n';
    return functions ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "constant-table-loads", LLVM_VERSION_STRING,
    [](PassBuilder &builder) { builder.registerPipelineParsingCallback(
      [](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-constant-table-loads") return false;
        passes.addPass(ConstantTables()); return true;
      }); }};
}
