// SPDX-License-Identifier: GPL-2.0-only
/* Bind BTF-annotated native context pairs through verifier-tracked kfuncs. */
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

#include <cstdlib>
#include <fstream>
#include <map>
#include <set>
#include <string>

using namespace llvm;

namespace {
struct ContextPair {
  std::string acquire;
  std::string release;
};

static std::map<std::string, ContextPair> readPairs(const char *path) {
  std::ifstream input(path);
  std::string line;
  if (!input || !std::getline(input, line) ||
      line != "acquire\trelease\tpointer_type")
    report_fatal_error("invalid BTF context-pair table");
  std::map<std::string, ContextPair> pairs;
  while (std::getline(input, line)) {
    size_t first = line.find('\t'), second = line.find('\t', first + 1);
    if (first == std::string::npos || second == std::string::npos ||
        line.find('\t', second + 1) != std::string::npos)
      report_fatal_error("invalid BTF context-pair row");
    ContextPair pair{line.substr(0, first),
                     line.substr(first + 1, second - first - 1)};
    if (pair.acquire.empty() || pair.release.empty() ||
        !pairs.emplace(pair.acquire, pair).second)
      report_fatal_error("duplicate BTF context-pair acquire");
  }
  if (input.bad()) report_fatal_error("cannot read BTF context-pair table");
  return pairs;
}

static bool declaration(CallInst *call, StringRef name) {
  Function *callee = call->getCalledFunction();
  return callee && callee->isDeclaration() && callee->getName() == name &&
         !callee->getMetadata("ebpfos.component.import") &&
         callee->getReturnType()->isVoidTy() && callee->arg_size() == 1 &&
         callee->getArg(0)->getType()->isPointerTy() &&
         call->arg_size() == 1 && !call->isMustTailCall();
}

static DIType *argumentType(Function *function) {
  DISubprogram *old = function->getSubprogram();
  auto *type = old ? dyn_cast<DISubroutineType>(old->getType()) : nullptr;
  return type && type->getTypeArray().size() == 2 ?
      dyn_cast_or_null<DIType>(type->getTypeArray()[1]) : nullptr;
}

static void describe(Module &module, Function *original, Function *wrapper,
                     bool returnsPointer) {
  DISubprogram *old = original->getSubprogram();
  DIBuilder debug(module, true);
  DIType *argument = argumentType(original);
  DIType *result = returnsPointer ? argument : nullptr;
  auto *type = debug.createSubroutineType(
      debug.getOrCreateTypeArray({result, argument}));
  wrapper->setSubprogram(DISubprogram::get(
      module.getContext(), old->getScope(), wrapper->getName(),
      wrapper->getName(), old->getFile(), old->getLine(), type,
      old->getScopeLine(), nullptr, 0, 0, old->getFlags(),
      old->getSPFlags(), old->getUnit()));
  debug.finalize();
  wrapper->setSection(".ksyms");
}

struct ContextPairs : PassInfoMixin<ContextPairs> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("U_CONTEXT_PAIRS");
    if (!path) return PreservedAnalyses::all();
    auto pairs = readPairs(path);
    if (pairs.empty()) return PreservedAnalyses::all();
    bool changed = false;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      DominatorTree dominance(function);
      for (const auto &[name, pair] : pairs) {
        SmallVector<CallInst *, 8> acquires, releases;
        for (Instruction &instruction : instructions(function)) {
          auto *call = dyn_cast<CallInst>(&instruction);
          if (!call) continue;
          if (declaration(call, pair.acquire)) acquires.push_back(call);
          if (declaration(call, pair.release)) releases.push_back(call);
        }
        if (acquires.empty() || releases.empty()) continue;
        std::map<CallInst *, SmallVector<CallInst *, 4>> matched;
        for (CallInst *release : releases) {
          CallInst *owner = nullptr;
          bool ambiguous = false;
          for (CallInst *acquire : acquires) {
            if (acquire->getArgOperand(0) != release->getArgOperand(0) ||
                !dominance.dominates(acquire, release)) continue;
            if (owner) ambiguous = true;
            owner = acquire;
          }
          if (owner && !ambiguous) matched[owner].push_back(release);
        }
        for (auto &[acquire, owners] : matched) {
          Function *acquireFn = acquire->getCalledFunction();
          Function *releaseFn = owners.front()->getCalledFunction();
          Type *pointer = acquire->getArgOperand(0)->getType();
          if (releaseFn->getArg(0)->getType() != pointer ||
              !argumentType(acquireFn) || !argumentType(releaseFn)) continue;
          std::string getterName = "bpf_ebpfos_import_acquire_" + pair.acquire;
          std::string putterName = "bpf_ebpfos_import_release_" + pair.release;
          auto *getterType = FunctionType::get(pointer, {pointer}, false);
          auto *putterType = FunctionType::get(Type::getVoidTy(module.getContext()),
                                               {pointer}, false);
          Function *existingGetter = module.getFunction(getterName);
          Function *existingPutter = module.getFunction(putterName);
          if ((existingGetter && existingGetter->getFunctionType() != getterType) ||
              (existingPutter && existingPutter->getFunctionType() != putterType))
            continue;
          auto *getter = cast<Function>(module.getOrInsertFunction(
              getterName, getterType).getCallee());
          auto *putter = cast<Function>(module.getOrInsertFunction(
              putterName, putterType).getCallee());
          describe(module, acquireFn, getter, true);
          describe(module, releaseFn, putter, false);
          IRBuilder<> builder(acquire);
          builder.SetCurrentDebugLocation(acquire->getDebugLoc());
          Value *token = builder.CreateCall(getter, {acquire->getArgOperand(0)},
                                            "u.context.token");
          for (CallInst *release : owners) {
            IRBuilder<> atRelease(release);
            atRelease.SetCurrentDebugLocation(release->getDebugLoc());
            atRelease.CreateCall(putter, {token});
            release->eraseFromParent();
          }
          acquire->eraseFromParent();
          changed = true;
        }
      }
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-context-pairs", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-context-pairs") return false;
                  passes.addPass(ContextPairs());
                  return true;
                });
          }};
}
