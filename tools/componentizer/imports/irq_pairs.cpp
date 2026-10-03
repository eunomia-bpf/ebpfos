// SPDX-License-Identifier: GPL-2.0
/* Carry a native irqsave/restore pair through the stock verifier's flag slot. */
#include "llvm/ADT/SmallVector.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"

using namespace llvm;
using namespace llvm::PatternMatch;

static bool exactAsm(const CallBase *call, StringRef text, StringRef constraints,
                     bool sideEffect) {
  const auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
  return assembly && assembly->hasSideEffects() == sideEffect &&
         assembly->getAsmString() == text &&
         assembly->getConstraintString() == constraints;
}

struct SaveShape {
  CallInst *flags;
  CallInst *disable;
};

static std::optional<SaveShape> saveShape(Function *function) {
  if (!function || function->isDeclaration() ||
      !function->getReturnType()->isIntegerTy(64)) return std::nullopt;
  for (Instruction &instruction : instructions(function)) {
    auto *flags = dyn_cast<CallInst>(&instruction);
    if (!exactAsm(flags, "# __raw_save_flags\n\tpushf ; pop $0",
                  "=r,~{memory},~{dirflag},~{fpsr},~{flags}", true) ||
        !flags->arg_empty() || !flags->getType()->isIntegerTy(64)) continue;
    if (flags->getParent() != &function->getEntryBlock()) continue;
    bool firstAction = true;
    for (Instruction &before : function->getEntryBlock()) {
      if (&before == flags) break;
      firstAction &= before.isDebugOrPseudoInst() || isa<AllocaInst>(before);
    }
    if (!firstAction) continue;
    auto *disable = dyn_cast_or_null<CallInst>(flags->getNextNonDebugInstruction());
    if (!exactAsm(disable, "cli", "~{memory},~{dirflag},~{fpsr},~{flags}", true) ||
        !disable->arg_empty() || !disable->getType()->isVoidTy()) continue;
    bool onlyReturned = !flags->use_empty();
    for (User *user : flags->users())
      onlyReturned &= isa<ReturnInst>(user) &&
                      cast<ReturnInst>(user)->getReturnValue() == flags;
    bool allReturns = true, hasReturn = false;
    for (Instruction &body : instructions(function))
      if (auto *ret = dyn_cast<ReturnInst>(&body)) {
        hasReturn = true;
        allReturns &= ret->getReturnValue() == flags;
      }
    if (onlyReturned && hasReturn && allReturns)
      return SaveShape{flags, disable};
  }
  return std::nullopt;
}

struct RestoreShape {
  unsigned flagIndex;
  BranchInst *guard;
  CallInst *enable;
  BasicBlock *join;
};

static std::optional<RestoreShape> restoreShape(Function *function) {
  if (!function || function->isDeclaration() ||
      !function->getReturnType()->isVoidTy()) return std::nullopt;
  unsigned index = 0;
  for (Argument &argument : function->args()) {
    if (!argument.getType()->isIntegerTy(64) || !argument.hasOneUse()) {
      ++index; continue;
    }
    auto *mask = dyn_cast<BinaryOperator>(*argument.user_begin());
    if (!mask || mask->getOpcode() != Instruction::And || !mask->hasOneUse() ||
        mask->getOperand(0) != &argument ||
        !match(mask->getOperand(1), m_SpecificInt(512))) {
      ++index; continue;
    }
    auto *zero = dyn_cast<ICmpInst>(*mask->user_begin());
    if (!zero || !zero->hasOneUse() || zero->getPredicate() != ICmpInst::ICMP_EQ ||
        zero->getOperand(0) != mask || !match(zero->getOperand(1), m_Zero())) {
      ++index; continue;
    }
    auto *guard = dyn_cast<BranchInst>(*zero->user_begin());
    if (!guard || !guard->isConditional() || guard->getCondition() != zero) {
      ++index; continue;
    }
    BasicBlock *join = guard->getSuccessor(0);
    BasicBlock *enableBlock = guard->getSuccessor(1);
    if (enableBlock->getSinglePredecessor() != guard->getParent() ||
        !isa<BranchInst>(enableBlock->getTerminator()) ||
        !cast<BranchInst>(enableBlock->getTerminator())->isUnconditional() ||
        cast<BranchInst>(enableBlock->getTerminator())->getSuccessor(0) != join ||
        !join->phis().empty()) {
      ++index; continue;
    }
    CallInst *enable = nullptr;
    for (Instruction &instruction : *enableBlock) {
      if (instruction.isDebugOrPseudoInst() || instruction.isTerminator()) continue;
      auto *call = dyn_cast<CallInst>(&instruction);
      if (enable || !exactAsm(call, "sti",
                  "~{memory},~{dirflag},~{fpsr},~{flags}", true) ||
          !call->arg_empty() || !call->getType()->isVoidTy()) {
        enable = nullptr; break;
      }
      enable = call;
    }
    if (enable) return RestoreShape{index, guard, enable, join};
    ++index;
  }
  return std::nullopt;
}

static Function *cloneBody(Function *source, StringRef suffix) {
  Module *module = source->getParent();
  Function *copy = Function::Create(source->getFunctionType(),
      GlobalValue::InternalLinkage, source->getName() + suffix, module);
  copy->copyAttributesFrom(source);
  copy->setLinkage(GlobalValue::InternalLinkage);
  ValueToValueMapTy values;
  auto target = copy->arg_begin();
  for (Argument &arg : source->args()) values[&arg] = &*target++;
  SmallVector<ReturnInst *, 4> returns;
  CloneFunctionInto(copy, source, values,
                    CloneFunctionChangeType::LocalChangesOnly, returns);
  return copy;
}

static void describeIRQImports(Module &module) {
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) return;
  DIBuilder debug(module, true);
  DIType *word = debug.createBasicType("unsigned long", 64, dwarf::DW_ATE_unsigned);
  DIType *pointer = debug.createPointerType(word, 64);
  for (StringRef name : {"bpf_local_irq_save", "bpf_local_irq_restore"}) {
    Function *function = module.getFunction(name);
    if (!function || function->getSubprogram()) continue;
    auto *type = debug.createSubroutineType(
        debug.getOrCreateTypeArray({nullptr, pointer}));
    function->setSubprogram(debug.createFunction(unit->getFile(), name, name,
        unit->getFile(), 0, type, 0, DINode::FlagPrototyped,
        DISubprogram::SPFlagOptimized));
  }
  debug.finalize();
}

namespace {
struct IRQPairs : PassInfoMixin<IRQPairs> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<std::pair<CallInst *, CallInst *>, 16> pairs;
    for (Function &caller : module)
      for (Instruction &instruction : instructions(caller)) {
        auto *save = dyn_cast<CallInst>(&instruction);
        if (!save || !save->getCalledFunction() || !save->hasOneUse() ||
            !saveShape(save->getCalledFunction())) continue;
        auto *restore = dyn_cast<CallInst>(*save->user_begin());
        if (!restore || restore->getFunction() != &caller ||
            !restore->getCalledFunction()) continue;
        auto shape = restoreShape(restore->getCalledFunction());
        if (!shape || restore->getArgOperand(shape->flagIndex) != save) continue;
        pairs.push_back({save, restore});
      }
    if (pairs.empty()) return PreservedAnalyses::all();

    FunctionCallee irqSave = module.getOrInsertFunction("bpf_local_irq_save",
        FunctionType::get(Type::getVoidTy(module.getContext()),
                          {PointerType::get(module.getContext(), 0)}, false));
    FunctionCallee irqRestore = module.getOrInsertFunction("bpf_local_irq_restore",
        FunctionType::get(Type::getVoidTy(module.getContext()),
                          {PointerType::get(module.getContext(), 0)}, false));
    cast<Function>(irqSave.getCallee())->setSection(".ksyms");
    cast<Function>(irqRestore.getCallee())->setSection(".ksyms");
    DenseMap<Function *, Function *> saved, restored;
    for (auto [save, restore] : pairs) {
      Function *originalSave = save->getCalledFunction();
      Function *originalRestore = restore->getCalledFunction();
      if (!saved.count(originalSave)) {
        Function *copy = cloneBody(originalSave, ".u_irq_saved");
        SaveShape shape = *saveShape(copy);
        shape.flags->replaceAllUsesWith(ConstantInt::get(shape.flags->getType(), 0));
        shape.disable->eraseFromParent();
        shape.flags->eraseFromParent();
        saved[originalSave] = copy;
      }
      if (!restored.count(originalRestore)) {
        Function *copy = cloneBody(originalRestore, ".u_irq_restored");
        RestoreShape shape = *restoreShape(copy);
        IRBuilder<> builder(shape.guard);
        Argument *flag = copy->getArg(shape.flagIndex);
        builder.CreateCall(irqRestore, {builder.CreateIntToPtr(
            flag, PointerType::get(module.getContext(), 0))});
        builder.CreateBr(shape.join);
        shape.guard->eraseFromParent();
        EliminateUnreachableBlocks(*copy);
        restored[originalRestore] = copy;
      }
      IRBuilder<> entry(&*save->getFunction()->getEntryBlock().getFirstInsertionPt());
      Value *slot = entry.CreateAlloca(Type::getInt64Ty(module.getContext()),
                                       nullptr, "u.irq.flags");
      IRBuilder<> builder(save);
      builder.CreateCall(irqSave, {slot});
      save->setCalledFunction(saved[originalSave]);
      restore->setCalledFunction(restored[originalRestore]);
      unsigned index = restoreShape(originalRestore)->flagIndex;
      IRBuilder<> atRestore(restore);
      restore->setArgOperand(index, atRestore.CreatePtrToInt(
          slot, Type::getInt64Ty(module.getContext())));
    }
    // F's closure is emitted as a fresh unit. Drop only original definitions
    // that have no remaining IR users; other callers keep the source body.
    for (auto &[original, copy] : saved)
      if (original->use_empty()) original->setLinkage(GlobalValue::InternalLinkage);
    for (auto &[original, copy] : restored)
      if (original->use_empty()) original->setLinkage(GlobalValue::InternalLinkage);
    describeIRQImports(module);
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-irq-pairs", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-irq-pairs") return false;
                  passes.addPass(IRQPairs());
                  return true;
                });
          }};
}
