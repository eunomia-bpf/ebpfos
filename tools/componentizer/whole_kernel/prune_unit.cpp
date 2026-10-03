// SPDX-License-Identifier: GPL-2.0-only
// Remove copied native definitions that become unreachable after lowering.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"

#include <cstdlib>

using namespace llvm;

namespace {
class PruneUnit : public PassInfoMixin<PruneUnit> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *name = std::getenv("EBPFOS_UNIT_ENTRY");
    Function *entry = module.getFunction(name ? name : "f_probe_entry");
    if (!entry || entry->isDeclaration())
      report_fatal_error("prune-unit requires a defined BPF entry");

    SmallPtrSet<GlobalValue *, 32> live;
    SmallVector<GlobalValue *, 32> pending;
    auto enqueue = [&](GlobalValue *value) {
      if (live.insert(value).second) pending.push_back(value);
    };
    auto visit = [&](auto &&self, Value *value) -> void {
      if (auto *global = dyn_cast<GlobalValue>(value)) {
        enqueue(global);
      } else if (auto *constant = dyn_cast<Constant>(value)) {
        for (Value *operand : constant->operands()) self(self, operand);
      }
    };

    enqueue(entry);
    // The generated typed entry is a second verifier candidate. A native
    // function's section must not make it a new entry to this unit.
    if (Function *typed = module.getFunction("f_probe_fent"))
      if (!typed->isDeclaration()) enqueue(typed);
    for (GlobalVariable &global : module.globals())
      if (global.hasSection() &&
          (global.getSection() == "license" ||
           global.getSection() == ".maps" ||
           global.getSection() == "maps"))
        enqueue(&global);
    while (!pending.empty()) {
      GlobalValue *value = pending.pop_back_val();
      if (auto *function = dyn_cast<Function>(value)) {
        if (!function->isDeclaration())
          for (Instruction &instruction : instructions(function))
            for (Value *operand : instruction.operands())
              visit(visit, operand);
      } else if (auto *global = dyn_cast<GlobalVariable>(value)) {
        if (global->hasInitializer()) visit(visit, global->getInitializer());
      } else if (auto *alias = dyn_cast<GlobalAlias>(value)) {
        visit(visit, alias->getAliasee());
      }
    }

    unsigned internalized = 0;
    for (GlobalValue &value : module.global_values()) {
      if (live.contains(&value) || value.isDeclaration() ||
          value.hasLocalLinkage() || value.hasAppendingLinkage())
        continue;
      if (auto *object = dyn_cast<GlobalObject>(&value))
        if (object->hasComdat()) continue;
      value.setLinkage(GlobalValue::InternalLinkage);
      ++internalized;
    }
    errs() << "PRUNE_UNIT reachable=" << live.size()
           << " internalized=" << internalized << '\n';
    return internalized ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-prune-unit", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-prune-unit") return false;
                  passes.addPass(PruneUnit());
                  return true;
                });
          }};
}
