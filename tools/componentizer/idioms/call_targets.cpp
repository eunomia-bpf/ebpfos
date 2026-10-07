// SPDX-License-Identifier: GPL-2.0-only
// Read-only target-set census. No devirtualization, imports or code generation.
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <set>
#include <string>
using namespace llvm;
namespace {
using Names = std::set<std::string>;
json::Array names(const Names &items) {
  json::Array result;
  for (const auto &name : items) result.push_back(name);
  return result;
}
struct Targets {
  const DataLayout &layout;
  const CallBase &call;
  std::set<Value *> active;
  std::set<Function *> functions;
  Names forms, failures;
  unsigned visits = 0;
  bool unknown(StringRef reason) { failures.insert(reason.str()); return false; }
  bool resolve(Value *value, unsigned depth = 0) {
    if (depth > 32 || ++visits > 256) return unknown("analysis_limit");
    value = value->stripPointerCasts();
    if (!active.insert(value).second) return unknown("cyclic_value_flow");
    bool result = visit(value, depth);
    active.erase(value);
    return result;
  }
  bool visit(Value *value, unsigned depth) {
    if (auto *function = dyn_cast<Function>(value)) {
      // A known symbol is not an ABI/context proof. Do not guess through an
      // erased or mismatched function signature even in a measurement.
      if (function->getFunctionType() != call.getFunctionType() ||
          function->getCallingConv() != call.getCallingConv() ||
          function->getAddressSpace() != call.getCalledOperand()->getType()->getPointerAddressSpace())
        return unknown("signature_mismatch");
      functions.insert(function);
      return true;
    }
    if (auto *alias = dyn_cast<GlobalAlias>(value)) {
      if (alias->isInterposable()) return unknown("interposable_alias");
      forms.insert("alias");
      return resolve(alias->getAliasee(), depth + 1);
    }
    if (auto *select = dyn_cast<SelectInst>(value)) {
      forms.insert("select");
      bool left = resolve(select->getTrueValue(), depth + 1);
      bool right = resolve(select->getFalseValue(), depth + 1);
      return left && right;
    }
    if (auto *phi = dyn_cast<PHINode>(value)) {
      forms.insert("phi");
      bool complete = phi->getNumIncomingValues() != 0;
      for (Value *incoming : phi->incoming_values())
        complete = resolve(incoming, depth + 1) && complete;
      return complete;
    }
    if (auto *load = dyn_cast<LoadInst>(value)) {
      if (load->isVolatile() || load->isAtomic()) return unknown("ordered_load");
      int64_t offset = 0;
      Value *base = GetPointerBaseWithConstantOffset(load->getPointerOperand(), offset, layout);
      auto *global = dyn_cast<GlobalVariable>(base);
      if (!global) return unknown("nonconstant_load_address");
      if (!global->isConstant()) return unknown("mutable_global");
      if (!global->hasDefinitiveInitializer()) return unknown("nondefinitive_initializer");
      Constant *folded = ConstantFoldLoadFromConstPtr(global, load->getType(),
          APInt(layout.getIndexTypeSizeInBits(global->getType()), offset, true), layout);
      if (!folded) return unknown("unfoldable_initializer_load");
      forms.insert("immutable_initializer_load");
      return resolve(folded, depth + 1);
    }
    if (isa<ConstantPointerNull>(value)) return unknown("null_target");
    if (isa<UndefValue>(value) || isa<PoisonValue>(value)) return unknown("undefined_target");
    return unknown("unknown_operand");
  }
};
struct Census : PassInfoMixin<Census> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_CALL_TARGETS_OUT");
    if (!path) report_fatal_error("call-target census needs EBPFOS_CALL_TARGETS_OUT");
    json::Array functions;
    for (Function &function : module) {
      if (function.isIntrinsic()) continue;
      json::Array sites;
      unsigned instruction = 0;
      for (Instruction &inst : instructions(function)) {
        ++instruction;
        auto *call = dyn_cast<CallBase>(&inst);
        if (!call || call->isInlineAsm()) continue;
        // Match the existing census's definition of an indirect site. Direct
        // cast/alias calls are already in its graph and are not a new result.
        if (isa<Function>(call->getCalledOperand()->stripPointerCastsAndAliases())) continue;
        Targets targets{module.getDataLayout(), *call, {}, {}, {}, {}, 0};
        bool complete = targets.resolve(call->getCalledOperand());
        Names callees;
        if (complete) for (Function *callee : targets.functions)
          callees.insert(callee->getName().str());
        sites.push_back(json::Object{{"instruction", instruction},
            {"resolved", complete}, {"targets", names(callees)},
            {"forms", names(targets.forms)}, {"unknown_reasons", names(targets.failures)}});
      }
      functions.push_back(json::Object{{"function", function.getName().str()},
          {"declaration", function.isDeclaration()}, {"sites", std::move(sites)}});
    }
    json::Object report{{"schema", 1}, {"functions", std::move(functions)}};
    std::error_code error;
    raw_fd_ostream output(path, error);
    if (error) report_fatal_error("cannot write call-target census");
    output << formatv("{0:2}\n", json::Value(std::move(report)));
    return PreservedAnalyses::all();
  }
};
} // namespace
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-call-target-census", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
            ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-call-target-census") return false;
          passes.addPass(Census()); return true;
        });
      }};
}
