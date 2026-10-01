// SPDX-License-Identifier: GPL-2.0
// Audit source critical sections after Clang has inlined the arch wrappers.
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/CFG.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"

#include <cstdlib>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>

using namespace llvm;

namespace {
enum class LockOp { None, Lock, Unlock };

LockOp lockOp(StringRef name) {
  if (name.starts_with("_raw_spin_lock") || name.starts_with("spin_lock"))
    return LockOp::Lock;
  if (name.starts_with("_raw_spin_unlock") || name.starts_with("spin_unlock"))
    return LockOp::Unlock;
  return LockOp::None;
}

bool maySleep(StringRef name) {
  return name.contains("wait") || name.contains("sleep") ||
         name.contains("schedule") || name.contains("mutex_lock") ||
         name.contains("copy_") || name.contains("resched");
}

void reportMemory(raw_ostream &out, const Function &function,
                  const Instruction &instruction, StringRef kind,
                  const Value *pointer) {
  unsigned line = instruction.getDebugLoc() ?
      instruction.getDebugLoc().getLine() : 0;
  auto *type = cast<PointerType>(pointer->getType());
  out << function.getName() << '\t' << line << '\t' << kind << "\tas"
      << type->getAddressSpace();
  if (auto *gep = dyn_cast<GetElementPtrInst>(pointer->stripPointerCasts())) {
    if (auto *record = dyn_cast<StructType>(gep->getSourceElementType())) {
      if (record->hasName()) out << ':' << record->getName();
      if (gep->getNumIndices() == 2)
        if (auto *field = dyn_cast<ConstantInt>(gep->getOperand(2)))
          out << '.' << field->getZExtValue();
    }
  }
  out << '\n';
}

struct State {
  const Value *lock = nullptr;
  bool operator==(const State &other) const { return lock == other.lock; }
};

class SpinRegions : public PassInfoMixin<SpinRegions> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    std::unique_ptr<raw_fd_ostream> file;
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      SmallString<256> path(dir);
      sys::path::append(path, "spin-regions.tsv");
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (error) report_fatal_error("cannot write spin region report");
    }
    raw_ostream &out = file ? *file : errs();
    out << "function\tline\tkind\tdetail\n";
    bool strict = std::getenv("Z_SPIN_STRICT") != nullptr;
    bool failed = false;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      std::map<const BasicBlock *, State> incoming;
      std::vector<const BasicBlock *> queue{&function.getEntryBlock()};
      incoming.emplace(queue.front(), State{});
      for (size_t index = 0; index < queue.size(); ++index) {
        const BasicBlock *block = queue[index];
        State state = incoming.at(block);
        for (const Instruction &instruction : *block) {
          if (state.lock) {
            if (auto *load = dyn_cast<LoadInst>(&instruction))
              reportMemory(out, function, instruction, "load",
                           load->getPointerOperand());
            else if (auto *store = dyn_cast<StoreInst>(&instruction))
              reportMemory(out, function, instruction, "store",
                           store->getPointerOperand());
          }
          auto *call = dyn_cast<CallBase>(&instruction);
          if (!call) continue;
          const Function *callee = call->getCalledFunction();
          if (callee && callee->isIntrinsic()) continue;
          StringRef name = callee ? callee->getName() : StringRef("<indirect>");
          LockOp op = lockOp(name);
          unsigned line = instruction.getDebugLoc() ?
              instruction.getDebugLoc().getLine() : 0;
          if (op == LockOp::Lock) {
            if (state.lock || !call->arg_size()) {
              out << function.getName() << '\t' << line
                  << "\tinvalid\tnested or missing lock argument\n";
              failed = true;
            } else {
              state.lock = call->getArgOperand(0)->stripPointerCasts();
              out << function.getName() << '\t' << line
                  << "\tlock\t" << name << '\n';
            }
          } else if (op == LockOp::Unlock) {
            const Value *argument = call->arg_size() ?
                call->getArgOperand(0)->stripPointerCasts() : nullptr;
            if (!state.lock || state.lock != argument) {
              out << function.getName() << '\t' << line
                  << "\tinvalid\tunbalanced or different lock\n";
              failed = true;
            } else {
              out << function.getName() << '\t' << line
                  << "\tunlock\t" << name << '\n';
              state.lock = nullptr;
            }
          } else if (state.lock) {
            bool sleeping = !callee || maySleep(name);
            out << function.getName() << '\t' << line << '\t'
                << (sleeping ? "sleeping_call" : "external_call")
                << '\t' << name << '\n';
            // An unresolved external call might sleep or invoke callbacks.
            // The outliner must prove its effect before moving this region.
            failed = true;
          }
        }
        if (isa<ReturnInst>(block->getTerminator()) && state.lock) {
          out << function.getName() << "\t0\tinvalid\treturn while locked\n";
          failed = true;
        }
        for (const BasicBlock *successor : successors(block)) {
          auto [found, fresh] = incoming.emplace(successor, state);
          if (fresh) queue.push_back(successor);
          else if (!(found->second == state)) {
            out << function.getName() << "\t0\tinvalid\tambiguous lock at join\n";
            failed = true;
          }
        }
      }
    }
    if (strict && failed)
      report_fatal_error("spin region has an unclassified effect or unbalanced lock");
    return PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "z-spin-regions", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("Z_SPIN_AUDIT"))
                    passes.addPass(SpinRegions());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "z-spin-regions") return false;
                  passes.addPass(SpinRegions());
                  return true;
                });
          }};
}
