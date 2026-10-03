// Bind one synthetic entry argument to a checked array-map value.
// This is a diagnostic compat-state root, not a live Linux object binding.
#include <llvm/IR/BasicBlock.h>
#include <llvm/Analysis/ScalarEvolution.h>
#include <llvm/Analysis/ScalarEvolutionExpressions.h>
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/Analysis/PostDominators.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Analysis/ConstantFolding.h>
#include <llvm/Analysis/InstructionSimplify.h>
#include <llvm/IR/Constants.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InlineAsm.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/GetElementPtrTypeIterator.h>
#include <llvm/IR/Module.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
#include <llvm/Transforms/Utils/ValueMapper.h>
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/ADT/SmallVector.h>
#include <cstdlib>
#include <map>
#include <optional>
#include <deque>
#include <set>
#include <tuple>
#include <vector>

using namespace llvm;

// Prove the full byte range of a GEP before binding its source to a map value.
// A SCEV range is only a selection hint; the stock verifier checks the BPF.
static bool gepRange(GetElementPtrInst &gep, const DataLayout &layout,
                     ScalarEvolution &se, int64_t &low, int64_t &high) {
  low = high = 0;
  for (auto it = gep_type_begin(gep), end = gep_type_end(gep); it != end; ++it) {
    Value *index = it.getOperand();
    int64_t first, last;
    if (auto *constant = dyn_cast<ConstantInt>(index)) {
      if (!constant->getValue().isSignedIntN(64)) return false;
      first = last = constant->getSExtValue();
    } else {
      ConstantRange range = se.getSignedRange(se.getSCEV(index));
      if (!range.getSignedMin().isNonNegative() ||
          !range.getSignedMax().isSignedIntN(64)) return false;
      first = range.getSignedMin().getSExtValue();
      last = range.getSignedMax().getSExtValue();
    }
    if (it.isStruct()) {
      if (!isa<ConstantInt>(index)) return false;
      uint64_t field = layout.getStructLayout(it.getStructType())
                           ->getElementOffset(unsigned(first));
      if (field > INT64_MAX ||
          __builtin_add_overflow(low, int64_t(field), &low) ||
          __builtin_add_overflow(high, int64_t(field), &high)) return false;
    } else {
      TypeSize stride = it.getSequentialElementStride(layout);
      if (stride.isScalable() || stride.getFixedValue() > INT64_MAX) return false;
      int64_t step = int64_t(stride.getFixedValue());
      int64_t loStep, hiStep;
      if (__builtin_mul_overflow(first, step, &loStep) ||
          __builtin_mul_overflow(last, step, &hiStep) ||
          __builtin_add_overflow(low, loStep, &low) ||
          __builtin_add_overflow(high, hiStep, &high)) return false;
    }
  }
  return true;
}

// Loaded pointers, ordinary calls and escapes remain unsupported.
static bool directAccess(Value *value, const DataLayout &layout,
                         ScalarEvolution &se, int64_t low, int64_t high,
                         uint64_t bytes, bool allowRead, Value *root,
                         const SmallPtrSetImpl<Value *> &boundRoots,
                         SmallPtrSetImpl<Value *> &seen,
                         bool &wrote, bool &read) {
  if (!seen.insert(value).second) return false;
  for (User *user : value->users()) {
    if (auto *store = dyn_cast<StoreInst>(user)) {
      if (store->getPointerOperand() != value) {
        // An intrusive list can store a bounded object's address in another
        // field. The destination must be the same root or an independently
        // proven root; its byte range is checked during that root's walk.
        const Value *destination = getUnderlyingObject(store->getPointerOperand());
        if (store->getValueOperand() != value ||
            (destination != root && !boundRoots.contains(destination)))
          return false;
        continue;
      }
      if (low < 0 || high < 0) return false;
      TypeSize size = layout.getTypeStoreSize(store->getValueOperand()->getType());
      if (size.isScalable() || uint64_t(high) > bytes ||
          size.getFixedValue() > bytes - uint64_t(high)) return false;
      wrote = true;
    } else if (auto *load = dyn_cast<LoadInst>(user)) {
      if (!allowRead || low < 0 || high < 0) return false;
      TypeSize size = layout.getTypeStoreSize(load->getType());
      if (size.isScalable() || uint64_t(high) > bytes ||
          size.getFixedValue() > bytes - uint64_t(high) ||
          load->getType()->isPointerTy()) return false;
      read = true;
    } else if (auto *fill = dyn_cast<MemSetInst>(user)) {
      auto *length = dyn_cast<ConstantInt>(fill->getLength());
      if (fill->getDest() != value || !length || fill->isVolatile() ||
          low < 0 || high < 0 || !length->getValue().isIntN(64) ||
          uint64_t(high) > bytes ||
          length->getZExtValue() > bytes - uint64_t(high)) return false;
      wrote = true;
    } else if (auto *copy = dyn_cast<MemTransferInst>(user)) {
      auto *length = dyn_cast<ConstantInt>(copy->getLength());
      if (!length || copy->isVolatile() || low < 0 || high < 0 ||
          !length->getValue().isIntN(64) || uint64_t(high) > bytes ||
          length->getZExtValue() > bytes - uint64_t(high)) return false;
      if (copy->getSource() == value) {
        if (!allowRead) return false;
        read = true;
      }
      if (copy->getDest() == value) wrote = true;
    } else if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
      int64_t loStep, hiStep, nextLow, nextHigh;
      if (!gepRange(*gep, layout, se, loStep, hiStep) ||
          __builtin_add_overflow(low, loStep, &nextLow) ||
          __builtin_add_overflow(high, hiStep, &nextHigh) ||
          !directAccess(gep, layout, se, nextLow, nextHigh, bytes, allowRead,
                        root, boundRoots,
                        seen, wrote, read)) return false;
    } else if (auto *cast = dyn_cast<CastInst>(user)) {
      if (!cast->getType()->isPointerTy() ||
          !directAccess(cast, layout, se, low, high, bytes, allowRead, root,
                        boundRoots,
                        seen, wrote, read)) return false;
    } else if (!isa<DbgInfoIntrinsic>(user)) {
      return false;
    }
  }
  return true;
}

static void localizeSubprogram(Function &function) {
  DISubprogram *old = function.getSubprogram();
  if (!old || old->isLocalToUnit()) return;
  auto flags = static_cast<DISubprogram::DISPFlags>(
      old->getSPFlags() | DISubprogram::SPFlagLocalToUnit);
  DISubprogram *local = DISubprogram::getDistinct(
      function.getContext(), old->getScope(), old->getName(),
      old->getLinkageName(), old->getFile(), old->getLine(), old->getType(),
      old->getScopeLine(), old->getContainingType(), old->getVirtualIndex(),
      old->getThisAdjustment(), old->getFlags(), flags, old->getUnit(),
      old->getTemplateParams(), old->getDeclaration(), old->getRetainedNodes(),
      old->getThrownTypes(), old->getAnnotations(), old->getTargetFuncName());
  ValueToValueMapTy mapping;
  mapping.MD()[old] = TrackingMDRef(local);
  RemapFunction(function, mapping,
                RF_IgnoreMissingLocals | RF_ReuseAndMutateDistinctMDs);
}

// Bind a checked root when a direct entry access (or one direct callee)
// necessarily dereferences that argument on every returning path.
static bool entryDereference(Value *argument, Function &function,
                             unsigned depth = 0) {
  PostDominatorTree postdom;
  postdom.recalculate(function);
  for (Instruction &instruction : instructions(function)) {
    if (!postdom.dominates(instruction.getParent(),
                           &function.getEntryBlock())) continue;
    Value *pointer = nullptr;
    if (auto *load = dyn_cast<LoadInst>(&instruction))
      pointer = load->getPointerOperand();
    else if (auto *store = dyn_cast<StoreInst>(&instruction))
      pointer = store->getPointerOperand();
    else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction))
      pointer = atomic->getPointerOperand();
    else if (auto *compare = dyn_cast<AtomicCmpXchgInst>(&instruction))
      pointer = compare->getPointerOperand();
    else if (auto *fill = dyn_cast<MemSetInst>(&instruction))
      pointer = fill->getDest();
    else if (auto *copy = dyn_cast<MemTransferInst>(&instruction))
      pointer = copy->getDest();
    if (pointer && getUnderlyingObject(pointer) == argument) return true;
    if (auto *call = dyn_cast<CallInst>(&instruction))
      if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
          assembly && StringRef(assembly->getAsmString()).contains("lock ")) {
        // LLVM's indirect constraints identify the actual memory arguments;
        // register outputs do not consume call operands. A locked memory
        // operation on this required path needs a valid diagnostic root just
        // like an AtomicRMWInst. P still lowers the operation, and the stock
        // verifier checks its complete memory proof.
        unsigned operand = 0;
        for (const InlineAsm::ConstraintInfo &constraint : assembly->ParseConstraints()) {
          if (constraint.Type == InlineAsm::isClobber ||
              (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect))
            continue;
          if (operand >= call->arg_size()) break;
          Value *value = call->getArgOperand(operand++);
          if (constraint.isIndirect && value->getType()->isPointerTy() &&
              getUnderlyingObject(value) == argument) return true;
        }
      }
    if (depth == 0)
      if (auto *call = dyn_cast<CallInst>(&instruction))
        if (Function *callee = call->getCalledFunction();
            callee && !callee->isDeclaration())
          for (unsigned i = 0; i < call->arg_size(); ++i)
            if (getUnderlyingObject(call->getArgOperand(i)) == argument &&
                entryDereference(callee->getArg(i), *callee, 1)) return true;
  }
  return false;
}

static bool testsNull(Value *argument, Function &function) {
  for (Instruction &instruction : instructions(function)) {
    if (auto *compare = dyn_cast<ICmpInst>(&instruction))
      if (compare->isEquality())
        for (unsigned side = 0; side < 2; ++side)
          if (isa<ConstantPointerNull>(compare->getOperand(1 - side)) &&
              getUnderlyingObject(compare->getOperand(side)) == argument)
            return true;
  }
  return false;
}

// A conditional direct scalar access can also justify a diagnostic map root.
// Keep a null-tested argument unbound: its original entry path may return
// without touching memory. Loaded pointers remain outside this rule.
static bool conditionalScalarAccess(Value *argument, Function &function) {
  if (testsNull(argument, function)) return false;
  bool accesses = false;
  for (Instruction &instruction : instructions(function)) {
    Value *pointer = nullptr;
    if (auto *load = dyn_cast<LoadInst>(&instruction)) {
      if (!load->getType()->isPointerTy()) pointer = load->getPointerOperand();
    } else if (auto *store = dyn_cast<StoreInst>(&instruction))
      pointer = store->getPointerOperand();
    else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction))
      pointer = atomic->getPointerOperand();
    else if (auto *compare = dyn_cast<AtomicCmpXchgInst>(&instruction))
      pointer = compare->getPointerOperand();
    if (pointer && getUnderlyingObject(pointer) == argument) accesses = true;
  }
  return accesses;
}

struct PointerFields {
  uint64_t bytes = 0;
  SmallVector<int64_t, 4> offsets;
};

// Build a diagnostic caller object, not a native ownership binding. Its
// pointer spills keep the original callee's loads visible to the verifier.
static std::optional<PointerFields> pointerFields(Value *argument,
    Function &function, const DataLayout &layout) {
  PointerFields fields;
  std::map<int64_t, bool> pointers;
  for (Instruction &instruction : instructions(function)) {
    Value *pointer = nullptr;
    Type *accessType = nullptr;
    bool pointerLoad = false;
    if (auto *load = dyn_cast<LoadInst>(&instruction)) {
      pointer = load->getPointerOperand(); accessType = load->getType();
      pointerLoad = accessType->isPointerTy();
    } else if (auto *store = dyn_cast<StoreInst>(&instruction)) {
      pointer = store->getPointerOperand(); accessType = store->getValueOperand()->getType();
    } else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction)) {
      pointer = atomic->getPointerOperand(); accessType = atomic->getValOperand()->getType();
    } else if (auto *compare = dyn_cast<AtomicCmpXchgInst>(&instruction)) {
      pointer = compare->getPointerOperand(); accessType = compare->getCompareOperand()->getType();
    } else if (auto *memory = dyn_cast<MemIntrinsic>(&instruction)) {
      if (getUnderlyingObject(memory->getRawDest()) == argument ||
          (isa<MemTransferInst>(memory) &&
           getUnderlyingObject(cast<MemTransferInst>(memory)->getRawSource()) == argument))
        return std::nullopt;
    } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
      if (isa<InlineAsm>(call->getCalledOperand()))
        for (Value *operand : call->args())
          if (operand->getType()->isPointerTy() &&
              getUnderlyingObject(operand) == argument) return std::nullopt;
    }
    if (!pointer || getUnderlyingObject(pointer) != argument) continue;
    int64_t offset = 0;
    if (GetPointerBaseWithConstantOffset(pointer, offset, layout) != argument ||
        offset < 0) return std::nullopt;
    TypeSize size = layout.getTypeStoreSize(accessType);
    if (size.isScalable() || uint64_t(offset) > 504 ||
        size.getFixedValue() > 504 - uint64_t(offset)) return std::nullopt;
    fields.bytes = std::max(fields.bytes, uint64_t(offset) + size.getFixedValue());
    if (pointerLoad) {
      // A BPF stack pointer spill occupies one aligned eight-byte slot.
      if (size.getFixedValue() != 8 || offset % 8) return std::nullopt;
      pointers[offset] = true;
    }
  }
  if (pointers.empty()) return std::nullopt;
  fields.bytes = alignTo(fields.bytes, uint64_t(8));
  for (auto [offset, _] : pointers) fields.offsets.push_back(offset);
  return fields;
}

struct PointerObject {
  int64_t minOffset = 0;
  uint64_t bytes = 0;
  uint64_t bias = 0;
  std::map<int64_t, unsigned> children;
  std::set<int64_t> words;
};

// Infer a finite diagnostic input layout from actual loads and direct calls.
// This does not prove native object ownership or replace verifier analysis.
class PointerGraph {
  const DataLayout &layout;
  ScalarEvolution &rangeAnalysis;
  Function &rangeFunction;
  uint64_t mapBytes;
  unsigned maxObjects;
  bool omitOpaqueLeaves;
  bool pointerFieldsSeen = false;
  using Scalars = DenseMap<Value *, ConstantInt *>;
  std::set<std::tuple<unsigned, Value *, int64_t, std::vector<ConstantInt *>>> seen;
  SmallVector<Function *, 8> calls;

  static std::optional<SmallVector<int64_t, 8>> finiteIndices(
      Value *value, SmallPtrSetImpl<Value *> &visiting, unsigned depth = 0) {
    if (auto *constant = dyn_cast<ConstantInt>(value)) {
      if (!constant->getValue().isSignedIntN(64)) return std::nullopt;
      return SmallVector<int64_t, 8>{constant->getSExtValue()};
    }
    if (depth > 8 || !visiting.insert(value).second) return std::nullopt;
    SmallVector<int64_t, 8> result;
    auto append = [&](Value *incoming) {
      auto values = finiteIndices(incoming, visiting, depth + 1);
      if (!values) return false;
      for (int64_t index : *values)
        if (!llvm::is_contained(result, index)) {
          if (result.size() == 8) return false;
          result.push_back(index);
        }
      return true;
    };
    bool complete = false;
    if (auto *select = dyn_cast<SelectInst>(value))
      complete = append(select->getTrueValue()) &&
                 append(select->getFalseValue());
    else if (auto *phi = dyn_cast<PHINode>(value)) {
      complete = true;
      for (Value *incoming : phi->incoming_values())
        if (!append(incoming)) { complete = false; break; }
    }
    visiting.erase(value);
    if (!complete) return std::nullopt;
    return result;
  }

  // Enumerate a small fixed array's possible slots for diagnostic input.
  // The source GEP remains dynamic; the verifier checks it.
  std::optional<SmallVector<int64_t, 8>> offsets(
      Value *pointer, Value *root, Function &function, Type *accessType,
      const Scalars &known) {
    int64_t constant = 0;
    if (baseWithOffset(pointer, constant, known) == root)
      return SmallVector<int64_t, 8>{constant};
    auto *gep = dyn_cast<GetElementPtrInst>(pointer);
    if (!gep || &function != &rangeFunction ||
        layout.getTypeStoreSize(accessType) != 8) return std::nullopt;
    int64_t base = 0;
    if (baseWithOffset(gep->getPointerOperand(), base, known) != root) return std::nullopt;
    SmallVector<int64_t, 8> result{base};
    unsigned dynamic = 0;
    Type *container = gep->getSourceElementType();
    unsigned position = 0;
    for (auto it = gep_type_begin(*gep), end = gep_type_end(*gep); it != end; ++it) {
      SmallVector<int64_t, 8> indices;
      if (auto *constant = dyn_cast<ConstantInt>(it.getOperand())) {
        if (!constant->getValue().isSignedIntN(64)) return std::nullopt;
        indices.push_back(constant->getSExtValue());
      } else {
        auto *array = dyn_cast<ArrayType>(container);
        TypeSize stride = it.getSequentialElementStride(layout);
        if (it.isStruct() || !array || stride.isScalable() ||
            stride.getFixedValue() != 8 || ++dynamic != 1 ||
            std::next(it) != end) return std::nullopt;
        SmallPtrSet<Value *, 8> visiting;
        auto exact = finiteIndices(it.getOperand(), visiting);
        if (exact) indices = std::move(*exact);
        else {
          const SCEV *expression = rangeAnalysis.getSCEV(it.getOperand());
          ConstantRange range = rangeAnalysis.getSignedRange(expression);
          // A monotone, nonwrapping affine recurrence stays between its
          // initial and final values. SCEV's exact exit expression retains
          // correlations that its context-free index range can lose.
          if (auto *recurrence = dyn_cast<SCEVAddRecExpr>(expression);
              recurrence && recurrence->isAffine() &&
              recurrence->hasNoSignedWrap() &&
              recurrence->getLoop()->contains(gep->getParent()) &&
              recurrence->getLoop()->getExitingBlock()) {
            auto *step = dyn_cast<SCEVConstant>(
                recurrence->getStepRecurrence(rangeAnalysis));
            if (step && step->getAPInt().isStrictlyPositive()) {
              const SCEV *exit = rangeAnalysis.getSCEVAtScope(
                  expression, recurrence->getLoop()->getParentLoop());
              if (exit != expression && !isa<SCEVCouldNotCompute>(exit)) {
                ConstantRange endpoints = rangeAnalysis.getSignedRange(
                    recurrence->getStart()).unionWith(
                        rangeAnalysis.getSignedRange(exit), ConstantRange::Signed);
                range = range.intersectWith(endpoints, ConstantRange::Signed);
              }
            }
          }
          if (range.isEmptySet() || !range.getSignedMin().isNonNegative() ||
              !range.getSignedMax().isSignedIntN(64) ||
              range.getSignedMax().getSExtValue() -
                  range.getSignedMin().getSExtValue() >= 8)
            return std::nullopt;
          for (int64_t index = range.getSignedMin().getSExtValue();
               index <= range.getSignedMax().getSExtValue(); ++index)
            indices.push_back(index);
        }
        for (int64_t index : indices)
          if (index < 0 || uint64_t(index) >= array->getNumElements())
            return std::nullopt;
      }
      SmallVector<int64_t, 8> next;
      for (int64_t prior : result)
        for (int64_t index : indices) {
          int64_t step = 0, offset = 0;
          if (it.isStruct()) {
            auto *structure = it.getStructType();
            if (index < 0 || uint64_t(index) >= structure->getNumElements())
              return std::nullopt;
            uint64_t field = layout.getStructLayout(structure)->getElementOffset(index);
            if (field > INT64_MAX) return std::nullopt;
            step = int64_t(field);
          } else {
            TypeSize stride = it.getSequentialElementStride(layout);
            if (stride.isScalable() || stride.getFixedValue() > INT64_MAX ||
                __builtin_mul_overflow(index, int64_t(stride.getFixedValue()),
                                       &step)) return std::nullopt;
          }
          if (__builtin_add_overflow(prior, step, &offset) ||
              next.size() == 8) return std::nullopt;
          next.push_back(offset);
        }
      result = std::move(next);
      if (position++ == 0) continue;
      if (it.isStruct())
        container = cast<StructType>(container)->getElementType(indices.front());
      else if (auto *array = dyn_cast<ArrayType>(container))
        container = array->getElementType();
      else return std::nullopt;
    }
    if (dynamic != 1) return std::nullopt;
    return result;
  }

  static ConstantInt *scalar(Value *value, const Scalars &known) {
    if (auto *constant = dyn_cast<ConstantInt>(value)) return constant;
    auto found = known.find(value);
    return found == known.end() ? nullptr : found->second;
  }

  // Resolve pointer selects only when an actual caller integer is known.
  // The original select and all source memory operations stay unchanged.
  static Value *underlying(Value *pointer, const Scalars &known) {
    for (unsigned depth = 0; depth != 16; ++depth) {
      Value *object = getUnderlyingObject(pointer);
      auto *selection = dyn_cast<SelectInst>(object);
      ConstantInt *condition = selection ? scalar(selection->getCondition(), known) : nullptr;
      if (!condition) return object;
      pointer = condition->isZero() ? selection->getFalseValue() : selection->getTrueValue();
    }
    return pointer;
  }

  Value *baseWithOffset(Value *pointer, int64_t &offset, const Scalars &known) {
    offset = 0;
    for (unsigned depth = 0; depth != 16; ++depth) {
      int64_t step = 0;
      Value *base = GetPointerBaseWithConstantOffset(pointer, step, layout);
      if (__builtin_add_overflow(offset, step, &offset)) return nullptr;
      // Actual constant caller integers can fix a GEP even when its source
      // index is an instruction or a callee argument. Keep that GEP intact.
      if (auto *gep = dyn_cast<GEPOperator>(base)) {
        APInt delta(layout.getIndexTypeSizeInBits(gep->getType()), 0);
        if (gep->accumulateConstantOffset(layout, delta,
              [&](Value &index, APInt &value) {
                ConstantInt *constant = scalar(&index, known);
                if (!constant) return false;
                value = constant->getValue();
                return true;
              }) && delta.isSignedIntN(64)) {
          if (__builtin_add_overflow(offset, delta.getSExtValue(), &offset)) return nullptr;
          pointer = gep->getPointerOperand();
          continue;
        }
      }
      auto *selection = dyn_cast<SelectInst>(base);
      ConstantInt *condition = selection ? scalar(selection->getCondition(), known) : nullptr;
      if (!condition) return base;
      pointer = condition->isZero() ? selection->getFalseValue() : selection->getTrueValue();
    }
    return nullptr;
  }

  // Only actual constant integer arguments can prune layout discovery. Map
  // contents remain unknown, and no source block or instruction is changed.
  SmallPtrSet<BasicBlock *, 16> reachable(Function &function, Scalars &known) {
    SmallPtrSet<BasicBlock *, 16> blocks;
    SmallVector<BasicBlock *, 16> pending{&function.getEntryBlock()};
    while (!pending.empty()) {
      BasicBlock *block = pending.pop_back_val();
      if (!blocks.insert(block).second) continue;
      for (Instruction &instruction : *block) {
        if (!instruction.getType()->isIntegerTy() ||
            !(isa<BinaryOperator>(instruction) || isa<CastInst>(instruction) ||
              isa<CmpInst>(instruction) || isa<SelectInst>(instruction))) continue;
        SmallVector<Value *, 4> operands;
        for (Value *operand : instruction.operands()) {
          ConstantInt *value = scalar(operand, known);
          operands.push_back(value ? value : operand);
        }
        if (auto *value = dyn_cast_or_null<ConstantInt>(
                simplifyInstructionWithOperands(&instruction, operands,
                                                SimplifyQuery(layout))))
          known[&instruction] = value;
      }
      Instruction *terminator = block->getTerminator();
      if (auto *branch = dyn_cast<BranchInst>(terminator); branch && branch->isConditional()) {
        if (ConstantInt *condition = scalar(branch->getCondition(), known)) {
          pending.push_back(branch->getSuccessor(condition->isZero() ? 1 : 0));
          continue;
        }
      } else if (auto *selection = dyn_cast<SwitchInst>(terminator)) {
        if (ConstantInt *condition = scalar(selection->getCondition(), known)) {
          pending.push_back(selection->findCaseValue(condition)->getCaseSuccessor());
          continue;
        }
      }
      for (BasicBlock *successor : successors(block)) pending.push_back(successor);
    }
    return blocks;
  }

  void recordWords(unsigned object, int64_t offset, uint64_t bytes) {
    if (!bytes) return;
    int64_t end = offset + int64_t(bytes);
    int64_t first = offset - ((offset % 8 + 8) % 8);
    for (int64_t word = first; word < end; word += 8)
      objects[object].words.insert(word);
  }

  // An internal sparse mirror must have no unmodeled pointer escapes.
  // Full unknown-map copies initialize its padding; these use restrictions
  // also keep source accesses within the layout that SROA will optimize.
  static bool modeledUses(Value *value, SmallPtrSetImpl<Value *> &visited,
                          unsigned depth = 0) {
    if (depth > 16) return false;
    if (!visited.insert(value).second) return true;
    for (User *user : value->users()) {
      if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
        if (!gep->hasAllConstantIndices() ||
            !modeledUses(gep, visited, depth + 1)) return false;
      } else if (auto *cast = dyn_cast<CastInst>(user)) {
        if (!cast->getType()->isPointerTy() ||
            !modeledUses(cast, visited, depth + 1)) return false;
      } else if (auto *load = dyn_cast<LoadInst>(user)) {
        if (load->getPointerOperand() != value ||
            (load->getType()->isPointerTy() &&
             !modeledUses(load, visited, depth + 1))) return false;
      } else if (auto *store = dyn_cast<StoreInst>(user)) {
        if (store->getPointerOperand() != value ||
            store->getValueOperand() == value) return false;
      } else if (auto *atomic = dyn_cast<AtomicRMWInst>(user)) {
        if (atomic->getPointerOperand() != value) return false;
      } else if (auto *compare = dyn_cast<AtomicCmpXchgInst>(user)) {
        if (compare->getPointerOperand() != value) return false;
      } else if (auto *memory = dyn_cast<MemIntrinsic>(user)) {
        if (memory->isVolatile() || !isa<ConstantInt>(memory->getLength()))
          return false;
      } else if (auto *call = dyn_cast<CallBase>(user)) {
        if (isa<DbgInfoIntrinsic>(call)) continue;
        Function *callee = call->getCalledFunction();
        if (!callee || callee->isDeclaration()) return false;
        for (unsigned i = 0; i < call->arg_size(); ++i)
          if (call->getArgOperand(i) == value &&
              (i >= callee->arg_size() ||
               !modeledUses(callee->getArg(i), visited, depth + 1))) return false;
      } else if (!isa<ICmpInst>(user)) return false;
    }
    return true;
  }

  bool collect(unsigned object, Value *root, Function &function, int64_t base,
               Scalars known) {
    std::vector<ConstantInt *> context;
    for (Argument &argument : function.args()) context.push_back(scalar(&argument, known));
    if (!seen.emplace(object, root, base, context).second) return true;
    auto blocks = reachable(function, known);
    for (Instruction &instruction : instructions(function)) {
      if (!blocks.contains(instruction.getParent())) continue;
      Value *pointer = nullptr;
      Type *accessType = nullptr;
      LoadInst *pointerLoad = nullptr;
      if (auto *load = dyn_cast<LoadInst>(&instruction)) {
        pointer = load->getPointerOperand(); accessType = load->getType();
        if (accessType->isPointerTy()) pointerLoad = load;
      } else if (auto *store = dyn_cast<StoreInst>(&instruction)) {
        pointer = store->getPointerOperand(); accessType = store->getValueOperand()->getType();
      } else if (auto *atomic = dyn_cast<AtomicRMWInst>(&instruction)) {
        pointer = atomic->getPointerOperand(); accessType = atomic->getValOperand()->getType();
      } else if (auto *compare = dyn_cast<AtomicCmpXchgInst>(&instruction)) {
        pointer = compare->getPointerOperand(); accessType = compare->getCompareOperand()->getType();
      } else if (auto *memory = dyn_cast<MemIntrinsic>(&instruction)) {
        SmallVector<Value *, 2> addresses{memory->getRawDest()};
        if (auto *transfer = dyn_cast<MemTransferInst>(memory))
          addresses.push_back(transfer->getRawSource());
        for (Value *address : addresses) {
          if (underlying(address, known) != root) continue;
          auto *length = dyn_cast<ConstantInt>(memory->getLength());
          int64_t offset = 0;
          if (memory->isVolatile() || !length || !length->getValue().isIntN(64) ||
              baseWithOffset(address, offset, known) != root ||
              __builtin_add_overflow(offset, base, &offset) || offset < 0 ||
              uint64_t(offset) > mapBytes || length->getZExtValue() > mapBytes - uint64_t(offset))
            return false;
          objects[object].bytes = std::max(objects[object].bytes,
                                          uint64_t(offset) + length->getZExtValue());
          recordWords(object, offset, length->getZExtValue());
        }
      } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
        for (unsigned index = 0; index < call->arg_size(); ++index) {
          Value *argument = call->getArgOperand(index);
          if (!argument->getType()->isPointerTy() ||
              underlying(argument, known) != root) continue;
          if (isa<InlineAsm>(call->getCalledOperand())) return false;
          Function *callee = call->getCalledFunction();
          if (!callee || callee->isDeclaration() || index >= callee->arg_size()) continue;
          int64_t offset = 0;
          if (baseWithOffset(argument, offset, known) != root ||
              __builtin_add_overflow(offset, base, &offset) ||
              llvm::is_contained(calls, callee)) return false;
          Scalars calleeScalars;
          for (unsigned argument = 0; argument < callee->arg_size(); ++argument)
            if (ConstantInt *value = scalar(call->getArgOperand(argument), known))
              calleeScalars[callee->getArg(argument)] = value;
          calls.push_back(callee);
          bool complete = collect(object, callee->getArg(index), *callee, offset,
                                  std::move(calleeScalars));
          calls.pop_back();
          if (!complete) return false;
        }
      }
      if (!pointer || underlying(pointer, known) != root) continue;
      auto candidates = offsets(pointer, root, function, accessType, known);
      if (!candidates) return false;
      TypeSize size = layout.getTypeStoreSize(accessType);
      for (int64_t offset : *candidates) {
        int64_t end = 0;
        if (__builtin_add_overflow(offset, base, &offset) ||
            size.isScalable() || size.getFixedValue() > mapBytes ||
            offset < -int64_t(mapBytes) ||
            __builtin_add_overflow(offset, int64_t(size.getFixedValue()), &end) ||
            end > int64_t(mapBytes)) return false;
        recordWords(object, offset, size.getFixedValue());
        objects[object].minOffset = std::min(objects[object].minOffset, offset);
        objects[object].bytes = std::max(objects[object].bytes,
                                        uint64_t(std::max<int64_t>(end, 0)));
        if (pointerLoad) {
          pointerFieldsSeen = true;
          if (size.getFixedValue() != 8 || offset % 8) return false;
          auto found = objects[object].children.find(offset);
          unsigned child;
          if (found == objects[object].children.end()) {
            // One temporary leaf can be inspected at the object limit; it
            // consumes no key if its contents are never accessed.
            if (objects.size() >= maxObjects + unsigned(omitOpaqueLeaves)) return false;
            child = objects.size();
            objects.emplace_back();
            objects[object].children[offset] = child;
          } else child = found->second;
          if (!collect(child, pointerLoad, function, 0, known)) return false;
          if (omitOpaqueLeaves && child + 1 == objects.size() &&
              !objects[child].bytes && !objects[child].minOffset &&
              objects[child].children.empty()) {
            // Keep opaque pointer bits as unknown map bytes. A pointer
            // whose contents are accessed still needs a typed child.
            objects[object].children.erase(offset);
            objects.pop_back();
            for (auto item = seen.begin(); item != seen.end();)
              if (std::get<0>(*item) == child) item = seen.erase(item);
              else ++item;
          }
          if (objects.size() > maxObjects) return false;
        }
      }
    }
    return true;
  }

public:
  std::deque<PointerObject> objects;
  PointerGraph(const DataLayout &layout, ScalarEvolution &rangeAnalysis,
               Function &rangeFunction, uint64_t mapBytes, unsigned maxObjects,
               bool omitOpaqueLeaves = false)
      : layout(layout), rangeAnalysis(rangeAnalysis), rangeFunction(rangeFunction),
        mapBytes(mapBytes), maxObjects(maxObjects), omitOpaqueLeaves(omitOpaqueLeaves) {}
  bool canShrink(Value *argument) {
    SmallPtrSet<Value *, 32> visited;
    return modeledUses(argument, visited);
  }
  bool build(Value *argument, Function &function, CallInst &entryCall) {
    objects.emplace_back();
    Scalars known;
    for (unsigned index = 0; index < function.arg_size(); ++index)
      if (auto *value = dyn_cast<ConstantInt>(entryCall.getArgOperand(index)))
        known[function.getArg(index)] = value;
    calls.push_back(&function);
    bool complete = collect(0, argument, function, 0, std::move(known));
    calls.pop_back();
    for (auto &object : objects) {
      object.bias = alignTo(uint64_t(-object.minOffset), uint64_t(8));
      if (object.bias > mapBytes || object.bytes > mapBytes - object.bias)
        return false;
      object.bytes = alignTo(object.bytes + object.bias, uint64_t(8));
      if (object.bytes > mapBytes) return false;
    }
    // Scalar-only callees also need a checked caller input. Their inferred
    // extent uses map storage; the stock verifier checks the source accesses.
    return complete && (pointerFieldsSeen || objects[0].bias || objects[0].bytes);
  }
};

static bool bindPointerFields(Module &module, Function &entry, Function &target,
    CallInst *call, GlobalVariable *map, Value *key,
    ArrayRef<unsigned> indices, ScalarEvolution &se) {
  const char *enabled = std::getenv("P_ROOT_POINTER_FIELDS");
  const char *graphMode = std::getenv("P_ROOT_POINTER_GRAPH");
  if (!enabled || StringRef(enabled) != "1") return false;
  bool graph = graphMode && StringRef(graphMode) == "1";
  const char *entryText = std::getenv("P_ROOT_ENTRIES");
  const char *byteText = std::getenv("P_ROOT_BYTES");
  if (!entryText || !byteText) return false;
  unsigned long entries = std::strtoul(entryText, nullptr, 10);
  uint64_t mapBytes = std::strtoull(byteText, nullptr, 10);
  unsigned nextKey = call->arg_size();
  uint64_t stackBytes = 0;
  bool usedSparse = false;
  for (unsigned index : indices) {
    if (nextKey >= entries) continue;
    std::deque<PointerObject> objects;
    bool sparse = false;
    auto stackSize = [](const std::deque<PointerObject> &objects, bool sparse) {
      uint64_t bytes = 0;
      for (const auto &object : objects)
        if (!object.children.empty() || object.bias) {
          uint64_t size = sparse ? object.words.size() * 8 : object.bytes;
          if (size > 504 - bytes) return uint64_t(505);
          bytes += size;
        }
      return bytes;
    };
    if (graph) {
      for (bool compact : {false, true}) {
        // Sparse mirrors require an internal diagnostic target that can be
        // inlined before ordinary SROA removes its unused struct padding.
        if (compact && !target.hasLocalLinkage()) break;
        for (bool omitOpaque : {false, true}) {
          PointerGraph model(module.getDataLayout(), se, target, mapBytes,
                             entries - nextKey + 1, omitOpaque);
          if (model.build(target.getArg(index), target, *call) &&
              (!compact || model.canShrink(target.getArg(index))) &&
              stackSize(model.objects, compact) <= 504 - stackBytes) {
            objects = std::move(model.objects);
            sparse = compact;
            break;
          }
        }
        if (!objects.empty()) break;
      }
    }
    // Unknown or oversized graphs keep the established shallow contract.
    if (objects.empty()) {
      auto fields = pointerFields(target.getArg(index), target, module.getDataLayout());
      if (!fields || fields->bytes > mapBytes ||
          fields->bytes > 504 - stackBytes || fields->offsets.size() > entries - nextKey)
        continue;
      objects.emplace_back();
      objects[0].bytes = fields->bytes;
      for (int64_t offset : fields->offsets) {
        unsigned child = objects.size();
        objects.emplace_back();
        objects[0].children[offset] = child;
      }
    }
    uint64_t bytes = stackSize(objects, sparse);
    stackBytes += bytes;
    usedSparse |= sparse;
    SmallVector<Value *, 16> values(objects.size(), nullptr);
    values[0] = call->getArgOperand(index);
    for (unsigned child = 1; child < objects.size(); ++child) {
      BasicBlock *start = call->getParent();
      BasicBlock *body = start->splitBasicBlock(call, "root.field.call");
      start->getTerminator()->eraseFromParent();
      IRBuilder<> builder(start);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      builder.CreateStore(builder.getInt32(nextKey++), key);
      FunctionType *helperType = FunctionType::get(builder.getPtrTy(),
          {builder.getPtrTy(), builder.getPtrTy()}, false);
      Value *helper = ConstantExpr::getIntToPtr(builder.getInt64(1), builder.getPtrTy());
      Value *value = builder.CreateCall(helperType, helper, {map, key}, "root.field");
      values[child] = value;
      BasicBlock *missing = BasicBlock::Create(module.getContext(), "root.field.missing", &entry);
      builder.CreateCondBr(builder.CreateIsNotNull(value), body, missing);
      IRBuilder<>(missing).CreateRet(builder.getInt32(-1));
    }
    SmallVector<Value *, 16> bound = values;
    for (unsigned node = 0; node < objects.size(); ++node) {
      if (objects[node].children.empty() && !objects[node].bias) continue;
      IRBuilder<> prologue(&*entry.getEntryBlock().getFirstInsertionPt());
      auto *object = prologue.CreateAlloca(ArrayType::get(prologue.getInt8Ty(), objects[node].bytes),
                                          nullptr, "root.object");
      object->setAlignment(Align(8));
      bound[node] = objects[node].bias ?
          prologue.CreateGEP(prologue.getInt8Ty(), object,
                             prologue.getInt64(objects[node].bias)) : object;
      IRBuilder<> builder(call);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      builder.CreateMemCpy(object, Align(8), values[node], Align(8), objects[node].bytes);
    }
    IRBuilder<> builder(call);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    for (unsigned node = 0; node < objects.size(); ++node)
      for (auto [offset, child] : objects[node].children) {
        Value *slot = builder.CreateGEP(builder.getInt8Ty(), bound[node], builder.getInt64(offset));
        builder.CreateAlignedStore(bound[child], slot, Align(8));
      }
    call->setArgOperand(index, bound[0]);
    errs() << "entry_pointer_fields target=" << target.getName() << " arg=" << index
           << " bytes=" << objects[0].bytes << " fields=" << objects[0].children.size()
           << " objects=" << objects.size() << " stack_bytes=" << bytes
           << " sparse=" << sparse << '\n';
  }
  return usedSparse;
}

class EntryRootPass : public PassInfoMixin<EntryRootPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &mam) {
    Function *entry = module.getFunction("f_probe_entry");
    GlobalVariable *map = module.getGlobalVariable("p_entry_root");
    const char *targetName = std::getenv("P_ROOT_TARGET");
    const char *indexText = std::getenv("P_ROOT_ARG_INDEX");
    if (!entry || !map || !targetName || !indexText)
      report_fatal_error("entry-root: missing entry, map, target, or argument index");
    Function *target = module.getFunction(targetName);
    CallInst *call = nullptr;
    for (Instruction &inst : instructions(*entry))
      if (auto *candidate = dyn_cast<CallInst>(&inst))
        if (candidate->getCalledFunction() == target) {
          if (call) report_fatal_error("entry-root: multiple target calls");
          call = candidate;
        }
    if (!call) report_fatal_error("entry-root: missing target call");
    // A preceding binding pass can preserve raw-assembly root requirements.
    // Enrich only its checked map lookups, without constructing them again.
    auto boundLookup = [&](Value *value) {
      auto *lookup = dyn_cast<CallInst>(value);
      if (!lookup || lookup->arg_size() != 2 || lookup->getArgOperand(0) != map)
        return false;
      auto *address = dyn_cast<ConstantExpr>(lookup->getCalledOperand());
      auto *number = address && address->getOpcode() == Instruction::IntToPtr ?
          dyn_cast<ConstantInt>(address->getOperand(0)) : nullptr;
      return number && number->equalsInt(1);
    };
    ScalarEvolution &se = mam.getResult<FunctionAnalysisManagerModuleProxy>(module)
                              .getManager().getResult<ScalarEvolutionAnalysis>(*target);
    SmallVector<unsigned, 8> indices;
    unsigned long index;
    if (StringRef(indexText) == "first-output" ||
        StringRef(indexText) == "first-input" ||
        StringRef(indexText) == "first-bounded" ||
        StringRef(indexText) == "all-bounded") {
      const char *sizeText = std::getenv("P_ROOT_BYTES");
      if (!sizeText) report_fatal_error("entry-root: missing root extent");
      char *end = nullptr;
      uint64_t bytes = std::strtoull(sizeText, &end, 10);
      if (!*sizeText || *end || !bytes)
        report_fatal_error("entry-root: invalid root extent");
      index = call->arg_size();
      bool bounded = StringRef(indexText) == "first-bounded";
      bool all = StringRef(indexText) == "all-bounded";
      unsigned long entries = 1;
      if (all) {
        const char *entriesText = std::getenv("P_ROOT_ENTRIES");
        if (!entriesText) report_fatal_error("entry-root: missing root entries");
        entries = std::strtoul(entriesText, &end, 10);
        if (!*entriesText || *end || !entries)
          report_fatal_error("entry-root: invalid root entries");
      }
      if (all) {
        SmallPtrSet<Value *, 16> boundRoots;
        SmallVector<char, 8> selected(call->arg_size(), 0);
        bool changed;
        do {
          changed = false;
          for (unsigned candidate = 0;
               candidate < call->arg_size() && candidate < entries; ++candidate) {
            if (selected[candidate] ||
                !isa<ConstantPointerNull>(call->getArgOperand(candidate))) continue;
            Value *root = target->getArg(candidate);
            SmallPtrSet<Value *, 16> seen;
            bool wrote = false, read = false;
            if (!directAccess(root, module.getDataLayout(), se, 0, 0, bytes,
                              true, root, boundRoots, seen, wrote, read) ||
                (!wrote && !read)) continue;
            indices.push_back(candidate);
            selected[candidate] = 1;
            boundRoots.insert(root);
            changed = true;
          }
        } while (changed);
      }
      if (all)
        for (unsigned candidate = 0;
             candidate < call->arg_size() && candidate < entries; ++candidate)
          if (boundLookup(call->getArgOperand(candidate))) indices.push_back(candidate);
      SmallPtrSet<Value *, 1> noOtherRoots;
      if (all && indices.empty())
        for (unsigned candidate = 0; candidate < call->arg_size(); ++candidate)
          if (isa<ConstantPointerNull>(call->getArgOperand(candidate)) &&
              (entryDereference(target->getArg(candidate), *target) ||
               conditionalScalarAccess(target->getArg(candidate), *target))) {
            indices.push_back(candidate);
            break;
          }
      // A complete diagnostic graph can bind another pointer argument even
      // when its dereference depends on source data. An explicit null test
      // retains the caller's null choice; otherwise the graph supplies a
      // valid non-null diagnostic object without changing the source body.
      const char *graphArguments = std::getenv("P_ROOT_GRAPH_ARGUMENTS");
      const char *graphMode = std::getenv("P_ROOT_POINTER_GRAPH");
      if (all && graphArguments && StringRef(graphArguments) == "1" &&
          graphMode && StringRef(graphMode) == "1")
        for (unsigned candidate = 0;
             candidate < call->arg_size() && candidate < entries; ++candidate) {
          if (llvm::is_contained(indices, candidate) ||
              !isa<ConstantPointerNull>(call->getArgOperand(candidate)) ||
              (!entryDereference(target->getArg(candidate), *target) &&
               testsNull(target->getArg(candidate), *target)) ||
              call->arg_size() >= entries) continue;
          for (bool omitOpaque : {false, true}) {
            PointerGraph model(module.getDataLayout(), se, *target, bytes,
                               entries - call->arg_size() + 1, omitOpaque);
            if (model.build(target->getArg(candidate), *target, *call)) {
              indices.push_back(candidate);
              break;
            }
          }
        }
      for (unsigned mode = 0; !all && mode < (bounded ? 2U : 1U); ++mode) {
        bool input = StringRef(indexText) == "first-input" ||
                     (bounded && mode == 1);
        for (unsigned candidate = 0; candidate < call->arg_size(); ++candidate) {
          if (!isa<ConstantPointerNull>(call->getArgOperand(candidate))) continue;
          SmallPtrSet<Value *, 16> seen;
          bool wrote = false, read = false;
          if (directAccess(target->getArg(candidate), module.getDataLayout(),
                           se, 0, 0, bytes, input, target->getArg(candidate),
                           noOtherRoots, seen, wrote, read) &&
              (input ? read : wrote)) {
            index = candidate;
            break;
          }
        }
        if (index < call->arg_size()) break;
      }
      if (!all && index < call->arg_size()) indices.push_back(index);
      if (indices.empty()) return PreservedAnalyses::all();
    } else {
      char *end = nullptr;
      index = std::strtoul(indexText, &end, 10);
      if (!*indexText || *end)
        report_fatal_error("entry-root: invalid argument index");
      indices.push_back(index);
    }
    for (unsigned candidate : indices)
      if (candidate >= call->arg_size() ||
          !call->getArgOperand(candidate)->getType()->isPointerTy() ||
          (!isa<ConstantPointerNull>(call->getArgOperand(candidate)) &&
           !boundLookup(call->getArgOperand(candidate))))
        report_fatal_error("entry-root: target argument is not a null or checked map pointer");
    if (const char *local = std::getenv("P_ROOT_INTERNALIZE_TARGET");
        local && StringRef(local) == "1") {
      target->setLinkage(GlobalValue::InternalLinkage);
      localizeSubprogram(*target);
    }

    bool all = StringRef(indexText) == "all-bounded";
    IRBuilder<> prologue(&*entry->getEntryBlock().getFirstInsertionPt());
    Value *key = prologue.CreateAlloca(prologue.getInt32Ty(), nullptr, "root.key");
    for (unsigned candidate : indices) {
      if (boundLookup(call->getArgOperand(candidate))) continue;
      BasicBlock *start = call->getParent();
      BasicBlock *body = start->splitBasicBlock(call, "root.call");
      start->getTerminator()->eraseFromParent();
      IRBuilder<> builder(start);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      Type *i32 = builder.getInt32Ty();
      Type *ptr = builder.getPtrTy();
      builder.CreateStore(builder.getInt32(all ? candidate : 0), key);
      FunctionType *helperType = FunctionType::get(ptr, {ptr, ptr}, false);
      Value *helper = ConstantExpr::getIntToPtr(
          ConstantInt::get(builder.getInt64Ty(), 1), ptr);
      Value *root = builder.CreateCall(helperType, helper, {map, key}, "root.value");
      Value *present = builder.CreateIsNotNull(root);
      BasicBlock *missing = BasicBlock::Create(module.getContext(), "root.missing", entry);
      builder.CreateCondBr(present, body, missing);
      IRBuilder<>(missing).CreateRet(ConstantInt::getSigned(i32, -1));
      call->setArgOperand(candidate, root);
    }
    if (bindPointerFields(module, *entry, *target, call, map, key, indices, se)) {
      target->removeFnAttr(Attribute::NoInline);
      target->addFnAttr(Attribute::AlwaysInline);
      mam.invalidate(module, PreservedAnalyses::none());
      ModulePassManager optimize;
      PassBuilder builder;
      if (Error error = builder.parsePassPipeline(optimize,
              "always-inline,function(sroa,early-cse,instcombine,simplifycfg,dse,sroa,instcombine)")) {
        consumeError(std::move(error));
        report_fatal_error("entry-root: could not build standard sparse mirror pipeline");
      }
      optimize.run(module, mam);
    }
    return PreservedAnalyses::none();
  }
};

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "p-entry-root", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "p-entry-root") return false;
                  passes.addPass(EntryRootPass());
                  return true;
                });
          }};
}
