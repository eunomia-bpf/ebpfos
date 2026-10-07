// SPDX-License-Identifier: GPL-2.0-only
// Read-only wait operand/CFG observations, not an effect ledger or inverse proof.
#include "llvm/Analysis/PostDominators.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <map>
#include <string>
#include <vector>
using namespace llvm;
namespace {
struct API { const char *family; bool cleanup; };
const std::map<std::string, API> APIs = {
    {"add_wait_queue", {"wait", false}},
    {"add_wait_queue_exclusive", {"wait", false}},
    {"add_wait_queue_priority", {"wait", false}},
    {"add_wait_queue_priority_exclusive", {"wait", false}},
    {"prepare_to_wait", {"wait", false}},
    {"prepare_to_wait_exclusive", {"wait", false}},
    {"prepare_to_wait_event", {"wait", false}},
    {"finish_wait", {"wait", true}}, {"remove_wait_queue", {"wait", true}},
    {"prepare_to_swait_exclusive", {"swait", false}},
    {"prepare_to_swait_event", {"swait", false}},
    {"finish_swait", {"swait", true}}, {"__finish_swait", {"swait", true}}};
const Function *callee(const CallBase &call) {
  return dyn_cast<Function>(call.getCalledOperand()->stripPointerCastsAndAliases());
}
std::string kind(const Value *value) {
  if (isa<AllocaInst>(value)) return "alloca";
  if (isa<Argument>(value)) return "argument";
  if (isa<GlobalValue>(value)) return "global";
  if (auto *instruction = dyn_cast<Instruction>(value)) return instruction->getOpcodeName();
  return "constant";
}
json::Object operand(const Value *value, const std::map<const Value *, unsigned> &ids) {
  const Value *plain = value->stripPointerCasts();
  const Value *base = getUnderlyingObject(plain);
  json::Object row{{"name", plain->getName().str()}, {"kind", kind(plain)},
      {"base_hint_name", base->getName().str()}, {"base_hint_kind", kind(base)}};
  auto at = ids.find(plain);
  if (at != ids.end()) row["value_id"] = at->second;
  at = ids.find(base);
  if (at != ids.end()) row["base_hint_value_id"] = at->second;
  return row;
}
struct Site { const CallBase *call; const Function *target; API api; unsigned id; };
struct Census : PassInfoMixin<Census> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    json::Array functions;
    uint64_t registrations = 0, cleanups = 0, matching = 0, postdominates = 0;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      std::map<const Value *, unsigned> ids;
      unsigned id = 0;
      for (const Argument &argument : function.args()) ids[&argument] = id++;
      std::vector<Site> sites;
      for (Instruction &instruction : instructions(function)) {
        ids[&instruction] = id++;
        auto *call = dyn_cast<CallBase>(&instruction);
        if (!call) continue;
        const Function *target = callee(*call);
        if (!target) continue;
        auto api = APIs.find(target->getName().split('.').first.str());
        if (api == APIs.end()) continue;
        if (call->arg_size() < 2 || !call->getArgOperand(0)->getType()->isPointerTy() ||
            !call->getArgOperand(1)->getType()->isPointerTy())
          report_fatal_error("selected wait API lacks head/entry pointer arguments");
        sites.push_back({call, target, api->second, ids.at(call)});
      }
      if (sites.empty()) continue;
      DominatorTree dominators(function);
      PostDominatorTree post(function);
      json::Array calls, pairs;
      for (const Site &site : sites) {
        registrations += !site.api.cleanup; cleanups += site.api.cleanup;
        calls.push_back(json::Object{{"instruction", site.id},
            {"callee", site.target->getName().str()}, {"family", site.api.family},
            {"role", site.api.cleanup ? "cleanup" : "registration_candidate"},
            {"reachable", dominators.isReachableFromEntry(site.call->getParent())},
            {"invoke", isa<InvokeInst>(site.call)},
            {"head", operand(site.call->getArgOperand(0), ids)},
            {"entry", operand(site.call->getArgOperand(1), ids)}});
      }
      for (const Site &registration : sites) {
        if (registration.api.cleanup) continue;
        for (const Site &cleanup : sites) {
          if (!cleanup.api.cleanup || std::string(registration.api.family) != cleanup.api.family) continue;
          bool sameHead = registration.call->getArgOperand(0)->stripPointerCasts() ==
                          cleanup.call->getArgOperand(0)->stripPointerCasts();
          bool sameEntry = registration.call->getArgOperand(1)->stripPointerCasts() ==
                           cleanup.call->getArgOperand(1)->stripPointerCasts();
          if (!sameHead && !sameEntry) continue;
          bool both = sameHead && sameEntry;
          // Same-block order matters: an earlier cleanup cannot undo a later registration.
          bool after = registration.call->getParent() == cleanup.call->getParent()
              ? registration.call->comesBefore(cleanup.call)
              : post.dominates(cleanup.call->getParent(), registration.call->getParent());
          bool dominates = dominators.dominates(registration.call, cleanup.call);
          matching += both; postdominates += both && after;
          pairs.push_back(json::Object{{"registration_instruction", registration.id},
              {"cleanup_instruction", cleanup.id}, {"same_head_operand", sameHead},
              {"same_entry_operand", sameEntry}, {"same_operand_pair", both},
              {"cleanup_cfg_postdominates", after}, {"registration_dominates_cleanup", dominates}});
        }
      }
      functions.push_back(json::Object{{"function", function.getName().str()},
          {"calls", std::move(calls)}, {"candidate_pairs", std::move(pairs)}});
    }
    json::Array apis;
    for (const auto &[name, api] : APIs)
      apis.push_back(json::Object{{"name", name}, {"family", api.family},
          {"role", api.cleanup ? "cleanup" : "registration_candidate"},
          {"head_argument", 0}, {"entry_argument", 1}});
    json::Object output{{"schema", 1}, {"apis", std::move(apis)},
        {"registration_candidate_sites", registrations}, {"cleanup_sites", cleanups},
        {"same_operand_pairs", matching}, {"same_operand_cfg_postdominant_pairs", postdominates},
        {"functions", std::move(functions)},
        {"scope", "Nominal cast-stripped head/entry operands and intraprocedural CFG dominance at selected wait APIs. Not runtime identity across loop iterations, actual registration, inverse effects, exhaustive cleanup, memory lifetime, sleep permission, restart lowering, quiescence or admission."}};
    const char *path = std::getenv("EBPFOS_WAIT_EFFECTS_OUT");
    if (!path) report_fatal_error("EBPFOS_WAIT_EFFECTS_OUT required");
    std::error_code error;
    raw_fd_ostream stream(path, error);
    if (error) report_fatal_error("cannot open wait effects output");
    stream << formatv("{0:2}\n", json::Value(std::move(output)));
    return PreservedAnalyses::all();
  }
};
} // namespace
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-wait-effects", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &manager,
                                                   ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-wait-effects") return false;
          manager.addPass(Census()); return true;
        });
      }};
}
