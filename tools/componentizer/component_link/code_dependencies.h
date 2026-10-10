// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../static_calls/binding.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/DenseSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include <set>

namespace component_link {
// Function values in data need compiled definitions just as direct calls do.
// Follow only constants actually used by a body, including referenced data
// initializers; module retention lists and debug metadata are not body uses.
// Binding values retain their candidate dependencies too. This records
// dependencies, never closes a mutable callback target set.
class CodeDependencies {
  using Targets = std::set<llvm::Function *>;
  llvm::DenseMap<llvm::GlobalValue *, Targets> globals;

  void visit(llvm::Constant *value, Targets &targets,
             llvm::DenseSet<llvm::Constant *> &seen) {
    llvm::SmallVector<llvm::Constant *, 16> pending{value};
    while (!pending.empty()) {
      auto *current = pending.pop_back_val();
      if (!seen.insert(current).second) continue;
      if (auto *function = llvm::dyn_cast<llvm::Function>(current)) {
        if (!function->isIntrinsic()) targets.insert(function);
        if (auto *record = ebpfos::binding(*function))
          for (auto *target : ebpfos::bindingTargets(*record))
            pending.push_back(target);
        continue; // The caller's closure walk visits the body separately.
      }
      if (auto *global = llvm::dyn_cast<llvm::GlobalValue>(current)) {
        auto cached = globals.find(global);
        if (cached != globals.end()) {
          targets.insert(cached->second.begin(), cached->second.end());
          continue;
        }
      }
      for (auto &operand : current->operands())
        if (auto *constant = llvm::dyn_cast<llvm::Constant>(operand))
          pending.push_back(constant);
    }
  }

  void collect(llvm::Constant *value, Targets &targets,
               llvm::DenseSet<llvm::Constant *> &seen) {
    llvm::SmallVector<llvm::Constant *, 16> pending{value};
    while (!pending.empty()) {
      auto *current = pending.pop_back_val();
      if (!seen.insert(current).second) continue;
      if (auto *global = llvm::dyn_cast<llvm::GlobalValue>(current)) {
        auto cached = globals.find(global);
        if (cached == globals.end()) {
          Targets complete;
          llvm::DenseSet<llvm::Constant *> initialized;
          visit(global, complete, initialized);
          // Cache only a completed walk. Caching a recursive prefix loses
          // dependencies when data initializers form a cycle.
          cached = globals.try_emplace(global, std::move(complete)).first;
        }
        targets.insert(cached->second.begin(), cached->second.end());
        continue;
      }
      // A constant GEP/cast still reaches the same cached global. Do not
      // rewalk its entire initializer for every referencing instruction.
      for (auto &operand : current->operands())
        if (auto *constant = llvm::dyn_cast<llvm::Constant>(operand))
          pending.push_back(constant);
    }
  }

public:
  Targets forFunction(llvm::Function &function) {
    Targets targets;
    llvm::DenseSet<llvm::Constant *> seen;
    for (auto &instruction : llvm::instructions(function))
      for (auto &operand : instruction.operands())
        if (auto *constant = llvm::dyn_cast<llvm::Constant>(operand))
          collect(constant, targets, seen);
    return targets;
  }
};
} // namespace component_link
