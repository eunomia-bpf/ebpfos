// SPDX-License-Identifier: GPL-2.0-only
// Compiler placement evidence for explicit stock scope kfuncs, not a proof.
// Cyclic CFGs/call graphs and unequal exit effects remain unresolved. Native
// imports may have additional effects; the stock verifier remains the oracle.
#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "../imports/native_section.h"
#include <array>
#include <cstdint>
#include <functional>
#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>

namespace component_scopes {
struct Site {
  std::string function, location;
  bool operator<(const Site &other) const {
    return function < other.function ||
           (function == other.function && location < other.location);
  }
};
using Sites = std::set<Site>;
struct Effect {
  // Each stack position retains alternative sites from equal-depth branches.
  // Pair combinations are placement candidates, not path-feasibility proofs.
  std::array<std::vector<Sites>, 2> opens, closes;
  std::set<std::string> pairs;
  bool merge(const Effect &other) {
    for (unsigned kind = 0; kind < 2; ++kind)
      if (opens[kind].size() != other.opens[kind].size() ||
          closes[kind].size() != other.closes[kind].size()) return false;
    for (unsigned kind = 0; kind < 2; ++kind) {
      for (unsigned i = 0; i < opens[kind].size(); ++i)
        opens[kind][i].insert(other.opens[kind][i].begin(), other.opens[kind][i].end());
      for (unsigned i = 0; i < closes[kind].size(); ++i)
        closes[kind][i].insert(other.closes[kind][i].begin(), other.closes[kind][i].end());
    }
    pairs.insert(other.pairs.begin(), other.pairs.end());
    return true;
  }
  bool balanced() const {
    return opens[0].empty() && opens[1].empty() &&
           closes[0].empty() && closes[1].empty();
  }
};
inline Effect then(Effect left, const Effect &right) {
  left.pairs.insert(right.pairs.begin(), right.pairs.end());
  for (unsigned kind = 0; kind < 2; ++kind) {
    for (const Sites &closers : right.closes[kind]) {
      if (left.opens[kind].empty()) left.closes[kind].push_back(closers);
      else {
        Sites openers = left.opens[kind].back(); left.opens[kind].pop_back();
        for (const Site &open : openers)
          for (const Site &close : closers)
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
  const std::map<std::string, uint64_t> *addresses;
  static int namedOperation(llvm::StringRef name) {
    if (name == "bpf_preempt_disable") return 0;
    if (name == "bpf_preempt_enable") return 1;
    if (name == "bpf_rcu_read_lock") return 2;
    if (name == "bpf_rcu_read_unlock") return 3;
    return -1;
  }
  int operation(llvm::CallBase &call) const {
    if (auto *callee = llvm::dyn_cast<llvm::Function>(call.getCalledOperand()->stripPointerCasts())) {
      if (callee->isDeclaration() && !callee->getMetadata("ebpfos.component.import"))
        return namedOperation(callee->getName());
    }
    // Native cutting and linking retain the original direct-call identity in
    // an inventory. A callback candidate alone does not establish an effect:
    // require the constant address to match this symbol in the supplied table.
    if (addresses && call.getType()->isVoidTy() && call.arg_empty()) {
      auto *inventory = call.getMetadata("ebpfos.indirect.targets");
      auto *kind = inventory && inventory->getNumOperands() == 2
          ? llvm::dyn_cast_or_null<llvm::MDString>(inventory->getOperand(0)) : nullptr;
      auto *record = kind && kind->getString() == "direct-native"
          ? llvm::dyn_cast_or_null<llvm::MDNode>(inventory->getOperand(1)) : nullptr;
      auto *name = record && record->getNumOperands()
          ? llvm::dyn_cast_or_null<llvm::MDString>(record->getOperand(0)) : nullptr;
      auto *pointer = llvm::dyn_cast<llvm::ConstantExpr>(call.getCalledOperand()->stripPointerCasts());
      auto *integer = pointer && pointer->getOpcode() == llvm::Instruction::IntToPtr
          ? llvm::dyn_cast<llvm::ConstantInt>(pointer->getOperand(0)) : nullptr;
      if (name && integer && integer->getBitWidth() <= 64 &&
          !call.getMetadata("ebpfos.component.import")) {
        auto found = addresses->find(name->getString().str());
        if (found != addresses->end() && found->second == integer->getZExtValue())
          return namedOperation(name->getString());
      }
    }
    // Native inventory candidates only. The machine compiler must still
    // recognize/validate/lower these forms before stock verification.
    auto *assembly = llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
    if (!native || !assembly || call.arg_size() != 2 ||
        call.getArgOperand(0) != call.getArgOperand(1)) return -1;
    auto *global = llvm::dyn_cast<llvm::GlobalVariable>(call.getArgOperand(0)->stripPointerCasts());
    if (!global || global->getName() != "__preempt_count" ||
        !ebpfos::nativeSection(*global).starts_with(".data..percpu")) return -1;
    if (assembly->getAsmString() == "incl %gs:$0" && call.getType()->isVoidTy() &&
        assembly->getConstraintString() == "=*m,*m,~{dirflag},~{fpsr},~{flags}") return 0;
    if (assembly->getAsmString() == "decl %gs:$0" && call.getType()->isIntegerTy(8) &&
        assembly->hasSideEffects() && assembly->getConstraintString() ==
            "=*m,={@cce},*m,~{memory},~{dirflag},~{fpsr},~{flags}") return 1;
    return -1;
  }
  std::set<llvm::Function *> relevant;
public:
  explicit Analysis(llvm::Module &module, bool nativeCandidates = false,
                    const std::map<std::string, uint64_t> *nativeAddresses = nullptr)
      : native(nativeCandidates), addresses(nativeAddresses) {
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
          (opening ? next.opens[kind] : next.closes[kind]).push_back({sites[&instruction]});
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
        if (!next) return std::nullopt;
        if (!suffix) suffix = next;
        else if (!suffix->merge(*next)) return std::nullopt;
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
