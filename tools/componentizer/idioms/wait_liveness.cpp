// SPDX-License-Identifier: GPL-2.0-only
// Read-only SSA liveness at declared scheduling calls, not restart lowering.
#include "llvm/IR/CFG.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <deque>
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace llvm;
namespace {
using Live = std::set<const Value *>;
const std::map<std::string, std::string> APIs = {
    {"__schedule", "core"}, {"schedule", "task"},
    {"schedule_idle", "idle"}, {"schedule_preempt_disabled", "task"},
    {"schedule_timeout", "timeout"},
    {"schedule_timeout_interruptible", "timeout"},
    {"schedule_timeout_killable", "timeout"},
    {"schedule_timeout_uninterruptible", "timeout"},
    {"io_schedule", "io"}, {"io_schedule_timeout", "io"},
    {"schedule_hrtimeout", "timeout"}, {"schedule_hrtimeout_range", "timeout"},
    {"schedule_hrtimeout_range_clock", "timeout"},
    {"preempt_schedule", "preemption"},
    {"preempt_schedule_notrace", "preemption"},
    {"preempt_schedule_irq", "preemption"}};

bool local(const Value *value, const Function &function) {
  // Cleared debug locations have no LLVM Value.
  if (!value) return false;
  if (auto *argument = dyn_cast<Argument>(value))
    return argument->getParent() == &function;
  if (auto *instruction = dyn_cast<Instruction>(value))
    return instruction->getFunction() == &function &&
           !instruction->getType()->isVoidTy();
  return false;
}
void backwards(const Instruction &instruction, Live &live) {
  if (isa<DbgInfoIntrinsic>(instruction)) return;
  live.erase(&instruction);
  // Phi inputs are uses on predecessor edges, never uses in the successor.
  if (isa<PHINode>(instruction)) return;
  for (const Use &operand : instruction.operands())
    if (local(operand.get(), *instruction.getFunction())) live.insert(operand.get());
}
Live outgoing(const BasicBlock &block,
              const std::map<const BasicBlock *, Live> &incoming) {
  Live result;
  for (const BasicBlock *successor : successors(&block)) {
    const Live &values = incoming.at(successor);
    result.insert(values.begin(), values.end());
    for (const PHINode &phi : successor->phis())
      for (unsigned i = 0; i < phi.getNumIncomingValues(); ++i)
        if (phi.getIncomingBlock(i) == &block &&
            local(phi.getIncomingValue(i), *block.getParent()))
          result.insert(phi.getIncomingValue(i));
  }
  return result;
}
std::string type(const Type *type) {
  std::string text;
  raw_string_ostream stream(text);
  type->print(stream);
  return text;
}
std::string file(const DISubprogram *scope) {
  if (!scope || !scope->getFile()) return "";
  StringRef name = scope->getFile()->getFilename();
  size_t start = name.find("kernel-src/");
  return (start == StringRef::npos ? name : name.substr(start + 11)).str();
}
const Function *callee(const CallBase &call) {
  return dyn_cast<Function>(call.getCalledOperand()->stripPointerCastsAndAliases());
}
std::string category(const Function *function) {
  if (!function) return "";
  auto found = APIs.find(function->getName().split('.').first.str());
  return found == APIs.end() ? "" : found->second;
}
json::Array describe(const Live &live, const Function &function,
                     const std::map<const Value *, unsigned> &ordinals,
                     const std::map<const Value *, std::set<std::string>> &labels) {
  std::map<unsigned, const Value *> ordered;
  for (const Value *value : live) ordered.emplace(ordinals.at(value), value);
  json::Array result;
  for (auto [ordinal, value] : ordered) {
    std::string kind = "argument";
    if (auto *instruction = dyn_cast<Instruction>(value)) kind = instruction->getOpcodeName();
    json::Array names;
    auto found = labels.find(value);
    if (found != labels.end()) for (const auto &name : found->second) names.push_back(name);
    result.push_back(json::Object{{"value_id", ordinal}, {"name", value->getName().str()},
        {"kind", kind}, {"type", type(value->getType())},
        {"pointer", value->getType()->isPointerTy()}, {"debug_names", std::move(names)}});
  }
  return result;
}
struct Census : PassInfoMixin<Census> {
  bool callers;
  explicit Census(bool callers = false) : callers(callers) {}
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    // A shortest known direct-call path to a selected API, not a sleep proof.
    std::map<const Function *, const Function *> toward;
    std::map<const Function *, std::set<const Function *>> parents;
    std::deque<const Function *> work;
    std::set<std::string> requested;
    if (callers) {
      const char *path = std::getenv("EBPFOS_WAIT_CALLERS");
      if (!path) report_fatal_error("EBPFOS_WAIT_CALLERS required for caller census");
      auto buffer = MemoryBuffer::getFile(path);
      if (!buffer) report_fatal_error("cannot read caller selection");
      SmallVector<StringRef> lines;
      (*buffer)->getBuffer().split(lines, '\n');
      for (StringRef line : lines) if (!line.trim().empty()) requested.insert(line.trim().str());
      for (Function &function : module) {
        if (!category(&function).empty()) {
          toward[&function] = nullptr;
          work.push_back(&function);
        }
        if (function.isDeclaration()) continue;
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallBase>(&instruction))
            if (const Function *target = callee(*call)) parents[target].insert(&function);
      }
      while (!work.empty()) {
        const Function *target = work.front(); work.pop_front();
        // Name order makes ties independent of allocation/pointer order.
        std::vector<const Function *> ordered(parents[target].begin(), parents[target].end());
        llvm::sort(ordered, [](const Function *a, const Function *b) { return a->getName() < b->getName(); });
        for (const Function *parent : ordered)
          if (!toward.count(parent)) {
            toward[parent] = target;
            work.push_back(parent);
          }
      }
    }
    json::Array functions;
    uint64_t sites = 0, pointers = 0, values = 0, unreachable = 0;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      if (callers && !requested.count(function.getName().str())) continue;
      std::set<const CallBase *> selected;
      unsigned indirect = 0, assembly = 0;
      for (Instruction &instruction : instructions(function)) {
        if (auto *call = dyn_cast<CallBase>(&instruction)) {
          const Function *target = callee(*call);
          if (callers ? toward.count(target) : !category(target).empty()) selected.insert(call);
          if (call->isInlineAsm()) ++assembly;
          else if (!callee(*call)) ++indirect;
        }
      }
      if (selected.empty()) continue;
      DominatorTree dominators(function);
      std::map<const Value *, unsigned> ordinals;
      std::map<const Value *, std::set<std::string>> labels;
      std::vector<const AllocaInst *> allocations;
      unsigned ordinal = 0;
      for (const Argument &argument : function.args()) ordinals[&argument] = ordinal++;
      for (const Instruction &instruction : instructions(function)) {
        ordinals[&instruction] = ordinal++;
        if (auto *allocation = dyn_cast<AllocaInst>(&instruction)) allocations.push_back(allocation);
        if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
          for (unsigned i = 0; i < debug->getNumVariableLocationOps(); ++i) {
            const Value *value = debug->getVariableLocationOp(i);
            if (local(value, function)) labels[value].insert(debug->getVariable()->getName().str());
          }
      }
      std::map<const BasicBlock *, Live> incoming;
      for (const BasicBlock &block : function) incoming.emplace(&block, Live{});
      bool changed;
      unsigned rounds = 0;
      do {
        changed = false;
        ++rounds;
        for (BasicBlock &block : llvm::reverse(function)) {
          Live live = outgoing(block, incoming);
          for (auto instruction = block.rbegin(); instruction != block.rend(); ++instruction)
            backwards(*instruction, live);
          if (incoming.at(&block) != live) {
            incoming[&block] = std::move(live);
            changed = true;
          }
        }
      } while (changed);
      std::map<const CallBase *, Live> after;
      for (const BasicBlock &block : function) {
        Live live = outgoing(block, incoming);
        for (auto instruction = block.rbegin(); instruction != block.rend(); ++instruction) {
          if (auto *call = dyn_cast<CallBase>(&*instruction); selected.count(call)) after[call] = live;
          backwards(*instruction, live);
        }
      }
      json::Array calls;
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallBase>(&instruction);
        if (!call || !selected.count(call)) continue;
        Live across = after.at(call);
        bool result_live = across.erase(call);
        Live arguments, allocas;
        json::Array constants;
        for (unsigned i = 0; i < call->arg_size(); ++i) {
          const Value *argument = call->getArgOperand(i);
          if (local(argument, function)) arguments.insert(argument);
          if (auto *integer = dyn_cast<ConstantInt>(argument); integer && integer->getBitWidth() <= 64)
            constants.push_back(json::Object{{"argument", i}, {"signed_value", integer->getSExtValue()}});
        }
        for (const AllocaInst *candidate : allocations)
          if (dominators.dominates(candidate, call)) allocas.insert(candidate);
        bool reachable = dominators.isReachableFromEntry(call->getParent());
        ++sites;
        values += across.size();
        for (const Value *value : across) pointers += value->getType()->isPointerTy();
        unreachable += !reachable;
        auto *normal = dyn_cast<CallInst>(call);
        json::Object record{{"instruction", ordinals.at(call)},
            {"callee", callee(*call)->getName().str()}, {"category", category(callee(*call))},
            {"reachable", reachable}, {"invoke", isa<InvokeInst>(call)},
            {"tail_call", normal && normal->isTailCall()}, {"line", instruction.getDebugLoc() ? instruction.getDebugLoc().getLine() : 0},
            {"live_across", describe(across, function, ordinals, labels)},
            {"result_live_after_return", result_live},
            {"local_argument_values", describe(arguments, function, ordinals, labels)},
            {"constant_integer_arguments", std::move(constants)},
            {"dominating_allocas", describe(allocas, function, ordinals, labels)}};
        if (callers) {
          json::Array path;
          const Function *target = callee(*call);
          while (target) { path.push_back(target->getName().str()); target = toward.at(target); }
          record["selection"] = category(callee(*call)).empty() ? "transitive_direct" : "declared_api";
          record["direct_path_to_api"] = std::move(path);
        }
        calls.push_back(std::move(record));
      }
      functions.push_back(json::Object{{"function", function.getName().str()},
          {"file", file(function.getSubprogram())}, {"dataflow_rounds", rounds},
          {"unresolved_indirect_sites", indirect}, {"inline_assembly_sites", assembly},
          {"calls", std::move(calls)}});
    }
    json::Array api;
    for (const auto &[name, kind] : APIs) api.push_back(json::Object{{"name", name}, {"category", kind}});
    json::Object output{{"schema", 1}, {"apis", std::move(api)},
        {"sites", sites}, {"live_value_occurrences", values},
        {"live_pointer_occurrences", pointers}, {"unreachable_sites", unreachable},
        {"scope", "Syntactic SSA liveness at selected declared scheduling calls. Not source-memory liveness, a continuation ABI, context/sleep permission, restart certification, drain completeness or stock admission."},
        {"functions", std::move(functions)}};
    if (callers) {
      json::Array names;
      for (const auto &name : requested) names.push_back(name);
      output["schema"] = 2;
      output["requested_callers"] = std::move(names);
      output["scope"] = "Selected caller-local SSA at direct calls with a known direct path to a declared scheduling API. Possible source reachability, not actual suspension, continuation generation, context/sleep permission, memory liveness, exhaustive target discovery, restart certification, drain completeness or stock admission.";
    }
    const char *path = std::getenv("EBPFOS_WAIT_LIVENESS_OUT");
    if (!path) report_fatal_error("EBPFOS_WAIT_LIVENESS_OUT required");
    std::error_code error;
    raw_fd_ostream stream(path, error);
    if (error) report_fatal_error("cannot open wait census output");
    stream << formatv("{0:2}\n", json::Value(std::move(output)));
    return PreservedAnalyses::all();
  }
};
} // namespace
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-wait-liveness", LLVM_VERSION_STRING,
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &manager,
                                                   ArrayRef<PassBuilder::PipelineElement>) {
          if (name != "ebpfos-wait-liveness" && name != "ebpfos-wait-caller-liveness") return false;
          manager.addPass(Census(name == "ebpfos-wait-caller-liveness"));
          return true;
        });
      }};
}
