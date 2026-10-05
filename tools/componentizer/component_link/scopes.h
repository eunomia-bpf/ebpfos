// SPDX-License-Identifier: GPL-2.0-only
// Compiler placement evidence for explicit stock scope kfuncs, not a proof.
// Cyclic CFGs/call graphs and unequal exit effects remain unresolved. Native
// imports may have additional effects; the stock verifier remains the oracle.+#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Module.h"
#include <array>
#include <functional>
#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>

namespace component_scopes {
struct Site {
  std::string function, location;
  bool operator==(const Site &other) const {
    return function == other.function && location == other.location;
  }
};
struct Effect {
  std::array<std::vector<Site>, 2> opens, closes;
  std::set<std::string> pairs;
  bool operator==(const Effect &other) const {
    return opens == other.opens && closes == other.closes;
  }
  bool balanced() const {
    return opens[0].empty() && opens[1].empty() &&
           closes[0].empty() && closes[1].empty();
  }
};
inline Effect then(Effect left, const Effect &right) {
  left.pairs.insert(right.pairs.begin(), right.pairs.end());
  for (unsigned kind = 0; kind < 2; ++kind) {
    for (const Site &close : right.closes[kind]) {
      if (left.opens[kind].empty()) left.closes[kind].push_back(close);
      else {
        Site open = left.opens[kind].back(); left.opens[kind].pop_back();
        if (open.function != close.function)
          left.pairs.insert(std::string(kind ? "rcu" : "preempt") + '\t' +
              open.function + '\t' + open.location + '\t' +
              close.function + '\t' + close.location);
      }
    }
    left.opens[kind].insert(left.opens[kind].end(), right.opens[kind].begin(), right.opens[kind].end());
  }
  return left;
}
class Analysis {
  std::set<llvm::Function *> active;
  std::map<llvm::Function *, std::optional<Effect>> cache;
  bool native;
  int operation(llvm::CallBase &call) const {
    if (auto *callee = llvm::dyn_cast<llvm::Function>(call.getCalledOperand()->stripPointerCasts())) {
      llvm::StringRef name = callee->getName();
      if (name == "bpf_preempt_disable") return 0;
      if (name == "bpf_preempt_enable") return 1;
      if (name == "bpf_rcu_read_lock") return 2;
      if (name == "bpf_rcu_read_unlock") return 3;
    }
    // Native inventory candidates only. The machine compiler must still
    // recognize/validate/lower these forms before stock verification.
    auto *assembly = llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
    if (!native || !assembly || call.arg_size() != 2 ||
        call.getArgOperand(0) != call.getArgOperand(1)) return -1;
    auto *global = llvm::dyn_cast<llvm::GlobalVariable>(call.getArgOperand(0)->stripPointerCasts());
    if (!global || global->getName() != "__preempt_count" ||
        !global->getSection().starts_with(".data..percpu")) return -1;
    if (assembly->getAsmString() == "incl %gs:$0" && call.getType()->isVoidTy() &&
        assembly->getConstraintString() == "=*m,*m,~{dirflag},~{fpsr},~{flags}") return 0;
    if (assembly->getAsmString() == "decl %gs:$0" && call.getType()->isIntegerTy(8) &&
        assembly->hasSideEffects() && assembly->getConstraintString() ==
            "=*m,={@cce},*m,~{memory},~{dirflag},~{fpsr},~{flags}") return 1;
    return -1;
  }
  std::set<llvm::Function *> relevant;
public:
  explicit Analysis(llvm::Module &module, bool nativeCandidates = false) : native(nativeCandidates) {
    std::map<llvm::Function *, std::set<llvm::Function *>> callers;
    std::vector<llvm::Function *> work;
    for (llvm::Function &function : module) {
      if (function.isDeclaration()) continue;
      for (llvm::Instruction &instruction : llvm::instructions(function)) {
        auto *call = llvm::dyn_cast<llvm::CallBase>(&instruction);
        if (!call) continue;
        if (operation(*call) >= 0 && relevant.insert(&function).second) work.push_back(&function);
        if (auto *callee = llvm::dyn_cast<llvm::Function>(call->getCalledOperand()->stripPointerCasts()))
          callers[callee].insert(&function);
      }
    }
    while (!work.empty()) {
      auto *callee = work.back(); work.pop_back();
      for (auto *caller : callers[callee])
        if (relevant.insert(caller).second) work.push_back(caller);
    }
  }
  std::optional<Effect> function(llvm::Function *function) {
    if (!function || function->isDeclaration() || !relevant.count(function)) return Effect{};
    if (auto it = cache.find(function); it != cache.end()) return it->second;
    if (!active.insert(function).second) return std::nullopt;
    std::map<llvm::BasicBlock *, unsigned> state;
    std::map<llvm::BasicBlock *, Effect> effects;
    std::map<llvm::Instruction *, Site> sites;
    unsigned index = 0;
    for (llvm::Instruction &instruction : llvm::instructions(function))
      sites[&instruction] = {function->getName().str(), std::to_string(index++)};
    std::function<std::optional<Effect>(llvm::BasicBlock *)> block =
        [&](llvm::BasicBlock *bb) -> std::optional<Effect> {
      if (state[bb] == 1) return std::nullopt;
      if (state[bb] == 2) return effects[bb];
      state[bb] = 1;
      Effect prefix;
      for (llvm::Instruction &instruction : *bb) {
        auto *call = llvm::dyn_cast<llvm::CallBase>(&instruction);
        if (!call) continue;
        if (!llvm::isa<llvm::CallInst>(call)) return std::nullopt;
        auto *callee = llvm::dyn_cast<llvm::Function>(call->getCalledOperand()->stripPointerCasts());
        int op = operation(*call);
        if (op < 0 && !callee) continue; // Unmodelled effects stay diagnostic.
        Effect next;
        if (op >= 0) {
          unsigned kind = op / 2;
          bool opening = !(op % 2);
          (opening ? next.opens[kind] : next.closes[kind]).push_back(sites[&instruction]);
        } else {
          auto effect = this->function(callee);
          if (!effect) return std::nullopt;
          next = *effect;
        }
        prefix = then(prefix, next);
      }
      auto *end = bb->getTerminator();
      if (llvm::isa<llvm::ReturnInst>(end)) {
        state[bb] = 2; effects[bb] = prefix; return prefix;
      }
      if (!llvm::isa<llvm::BranchInst>(end) && !llvm::isa<llvm::SwitchInst>(end)) return std::nullopt;
      std::optional<Effect> suffix;
      for (unsigned i = 0; i < end->getNumSuccessors(); ++i) {
        auto next = block(end->getSuccessor(i));
        if (!next || (suffix && !(*suffix == *next))) return std::nullopt;
        if (!suffix) suffix = next;
        else suffix->pairs.insert(next->pairs.begin(), next->pairs.end());
      }
      if (!suffix) return std::nullopt;
      Effect result = then(prefix, *suffix);
      state[bb] = 2; effects[bb] = result; return result;
    };
    auto result = block(&function->getEntryBlock());
    active.erase(function);
    cache[function] = result;
    return result;
  }
};
} // namespace component_scopes
