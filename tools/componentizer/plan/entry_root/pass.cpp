// Bind one synthetic entry argument to a checked array-map value.
// This is a diagnostic compat-state root, not a live Linux object binding.
#include <llvm/IR/BasicBlock.h>
#include <llvm/Analysis/ScalarEvolution.h>
#include <llvm/Analysis/PostDominators.h>
#include <llvm/Analysis/ValueTracking.h>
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

// A conditional direct scalar access can also justify a diagnostic map root.
// Keep a null-tested argument unbound: its original entry path may return
// without touching memory. Loaded pointers remain outside this rule.
static bool conditionalScalarAccess(Value *argument, Function &function) {
  bool accesses = false;
  for (Instruction &instruction : instructions(function)) {
    if (auto *compare = dyn_cast<ICmpInst>(&instruction))
      if (compare->isEquality())
        for (unsigned side = 0; side < 2; ++side)
          if (isa<ConstantPointerNull>(compare->getOperand(1 - side)) &&
              getUnderlyingObject(compare->getOperand(side)) == argument)
            return false;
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

static void bindPointerFields(Module &module, Function &entry, Function &target,
    CallInst *call, GlobalVariable *map, Value *key,
    ArrayRef<unsigned> indices) {
  const char *enabled = std::getenv("P_ROOT_POINTER_FIELDS");
  if (!enabled || StringRef(enabled) != "1") return;
  const char *entryText = std::getenv("P_ROOT_ENTRIES");
  const char *byteText = std::getenv("P_ROOT_BYTES");
  if (!entryText || !byteText) return;
  unsigned long entries = std::strtoul(entryText, nullptr, 10);
  uint64_t mapBytes = std::strtoull(byteText, nullptr, 10);
  // Child keys start beyond the original argument keys, preserving their
  // independent map values. The stack object must fit the BPF frame budget.
  unsigned nextKey = call->arg_size();
  uint64_t stackBytes = 0;
  for (unsigned index : indices) {
    auto fields = pointerFields(target.getArg(index), target, module.getDataLayout());
    if (!fields || fields->bytes > mapBytes ||
        fields->bytes > 504 - stackBytes || nextKey >= entries ||
        fields->offsets.size() > entries - nextKey) continue;
    IRBuilder<> prologue(&*entry.getEntryBlock().getFirstInsertionPt());
    auto *object = prologue.CreateAlloca(ArrayType::get(prologue.getInt8Ty(), fields->bytes),
                                        nullptr, "root.object");
    object->setAlignment(Align(8));
    stackBytes += fields->bytes;
    SmallVector<Value *, 4> children;
    for (int64_t offset : fields->offsets) {
      BasicBlock *start = call->getParent();
      BasicBlock *body = start->splitBasicBlock(call, "root.field.call");
      start->getTerminator()->eraseFromParent();
      IRBuilder<> builder(start);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      builder.CreateStore(builder.getInt32(nextKey++), key);
      FunctionType *helperType = FunctionType::get(builder.getPtrTy(),
          {builder.getPtrTy(), builder.getPtrTy()}, false);
      Value *helper = ConstantExpr::getIntToPtr(builder.getInt64(1), builder.getPtrTy());
      Value *child = builder.CreateCall(helperType, helper, {map, key}, "root.field");
      children.push_back(child);
      BasicBlock *missing = BasicBlock::Create(module.getContext(), "root.field.missing", &entry);
      builder.CreateCondBr(builder.CreateIsNotNull(child), body, missing);
      IRBuilder<>(missing).CreateRet(builder.getInt32(-1));
    }
    IRBuilder<> builder(call);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    // Keep scalar inputs unknown, as in the map-root control. Only the
    // pointer slots are supplied by the caller's diagnostic input contract.
    builder.CreateMemCpy(object, Align(8), call->getArgOperand(index), Align(8), fields->bytes);
    for (unsigned i = 0; i < fields->offsets.size(); ++i) {
      Value *slot = builder.CreateGEP(builder.getInt8Ty(), object,
                                      builder.getInt64(fields->offsets[i]));
      builder.CreateAlignedStore(children[i], slot, Align(8));
    }
    call->setArgOperand(index, object);
    errs() << "entry_pointer_fields target=" << target.getName() << " arg=" << index
           << " bytes=" << fields->bytes << " fields=" << fields->offsets.size() << '\n';
  }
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
      SmallPtrSet<Value *, 1> noOtherRoots;
      if (all && indices.empty())
        for (unsigned candidate = 0; candidate < call->arg_size(); ++candidate)
          if (isa<ConstantPointerNull>(call->getArgOperand(candidate)) &&
              (entryDereference(target->getArg(candidate), *target) ||
               conditionalScalarAccess(target->getArg(candidate), *target))) {
            indices.push_back(candidate);
            break;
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
          !isa<ConstantPointerNull>(call->getArgOperand(candidate)))
        report_fatal_error("entry-root: target argument is not a null pointer");
    if (const char *local = std::getenv("P_ROOT_INTERNALIZE_TARGET");
        local && StringRef(local) == "1") {
      target->setLinkage(GlobalValue::InternalLinkage);
      localizeSubprogram(*target);
    }

    bool all = StringRef(indexText) == "all-bounded";
    IRBuilder<> prologue(&*entry->getEntryBlock().getFirstInsertionPt());
    Value *key = prologue.CreateAlloca(prologue.getInt32Ty(), nullptr, "root.key");
    for (unsigned candidate : indices) {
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
    bindPointerFields(module, *entry, *target, call, map, key, indices);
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
