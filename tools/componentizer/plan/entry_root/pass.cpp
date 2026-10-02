// Bind one synthetic entry argument to a checked array-map value.
// This is a diagnostic compat-state root, not a live Linux object binding.
#include <llvm/IR/BasicBlock.h>
#include <llvm/IR/Constants.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Passes/PassPlugin.h>
#include <llvm/Transforms/Utils/ValueMapper.h>
#include <llvm/ADT/SmallPtrSet.h>
#include <cstdlib>

using namespace llvm;

// A diagnostic input may be read or written, but only through fixed offsets
// into the map value. Loaded pointers, calls and escapes remain unsupported.
static bool directAccess(Value *value, const DataLayout &layout, int64_t offset,
                         uint64_t bytes, bool allowRead,
                         SmallPtrSetImpl<Value *> &seen,
                         bool &wrote, bool &read) {
  if (!seen.insert(value).second) return false;
  for (User *user : value->users()) {
    if (auto *store = dyn_cast<StoreInst>(user)) {
      if (store->getPointerOperand() != value || offset < 0) return false;
      TypeSize size = layout.getTypeStoreSize(store->getValueOperand()->getType());
      if (size.isScalable() || uint64_t(offset) > bytes ||
          size.getFixedValue() > bytes - uint64_t(offset)) return false;
      wrote = true;
    } else if (auto *load = dyn_cast<LoadInst>(user)) {
      if (!allowRead || offset < 0) return false;
      TypeSize size = layout.getTypeStoreSize(load->getType());
      if (size.isScalable() || uint64_t(offset) > bytes ||
          size.getFixedValue() > bytes - uint64_t(offset) ||
          load->getType()->isPointerTy()) return false;
      read = true;
    } else if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
      APInt step(64, 0);
      int64_t next;
      if (!gep->accumulateConstantOffset(layout, step) ||
          __builtin_add_overflow(offset, step.getSExtValue(), &next) ||
          !directAccess(gep, layout, next, bytes, allowRead,
                        seen, wrote, read)) return false;
    } else if (auto *cast = dyn_cast<CastInst>(user)) {
      if (!cast->getType()->isPointerTy() ||
          !directAccess(cast, layout, offset, bytes, allowRead,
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

class EntryRootPass : public PassInfoMixin<EntryRootPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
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
    unsigned long index;
    if (StringRef(indexText) == "first-output" ||
        StringRef(indexText) == "first-input" ||
        StringRef(indexText) == "first-bounded") {
      const char *sizeText = std::getenv("P_ROOT_BYTES");
      if (!sizeText) report_fatal_error("entry-root: missing root extent");
      char *end = nullptr;
      uint64_t bytes = std::strtoull(sizeText, &end, 10);
      if (!*sizeText || *end || !bytes)
        report_fatal_error("entry-root: invalid root extent");
      index = call->arg_size();
      bool bounded = StringRef(indexText) == "first-bounded";
      for (unsigned mode = 0; mode < (bounded ? 2U : 1U); ++mode) {
        bool input = StringRef(indexText) == "first-input" ||
                     (bounded && mode == 1);
        for (unsigned candidate = 0; candidate < call->arg_size(); ++candidate) {
          if (!isa<ConstantPointerNull>(call->getArgOperand(candidate))) continue;
          SmallPtrSet<Value *, 16> seen;
          bool wrote = false, read = false;
          if (directAccess(target->getArg(candidate), module.getDataLayout(),
                           0, bytes, input, seen, wrote, read) &&
              (input ? read : wrote)) {
            index = candidate;
            break;
          }
        }
        if (index < call->arg_size()) break;
      }
      if (index == call->arg_size()) return PreservedAnalyses::all();
    } else {
      char *end = nullptr;
      index = std::strtoul(indexText, &end, 10);
      if (!*indexText || *end)
        report_fatal_error("entry-root: invalid argument index");
    }
    if (index >= call->arg_size() ||
        !call->getArgOperand(index)->getType()->isPointerTy() ||
        !isa<ConstantPointerNull>(call->getArgOperand(index)))
      report_fatal_error("entry-root: target argument is not a null pointer");
    if (const char *local = std::getenv("P_ROOT_INTERNALIZE_TARGET");
        local && StringRef(local) == "1") {
      target->setLinkage(GlobalValue::InternalLinkage);
      localizeSubprogram(*target);
    }

    BasicBlock *start = call->getParent();
    BasicBlock *body = start->splitBasicBlock(call, "root.call");
    start->getTerminator()->eraseFromParent();
    IRBuilder<> builder(start);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    Type *i32 = builder.getInt32Ty();
    Type *ptr = builder.getPtrTy();
    Value *key = builder.CreateAlloca(i32, nullptr, "root.key");
    builder.CreateStore(builder.getInt32(0), key);
    FunctionType *helperType = FunctionType::get(ptr, {ptr, ptr}, false);
    Value *helper = ConstantExpr::getIntToPtr(
        ConstantInt::get(builder.getInt64Ty(), 1), ptr);
    Value *root = builder.CreateCall(helperType, helper, {map, key}, "root.value");
    Value *present = builder.CreateIsNotNull(root);
    BasicBlock *missing = BasicBlock::Create(module.getContext(), "root.missing", entry);
    builder.CreateCondBr(present, body, missing);
    IRBuilder<>(missing).CreateRet(ConstantInt::getSigned(i32, -1));
    call->setArgOperand(index, root);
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
