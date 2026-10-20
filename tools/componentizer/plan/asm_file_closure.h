// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
#include <map>
#include <set>
#include <vector>

namespace asm_lifter {
// M2's direct-call structural measurement. This does not establish that a
// body compiles, that its inline assembly is lowered, or that it verifies.
struct AssemblyClosureSnapshot {
  using Names=std::set<std::string>;
  std::map<std::string,std::string> barriers;
  std::map<std::string,unsigned> counts;
  static AssemblyClosureSnapshot measure(llvm::Module &module,const Names &image) {
    using namespace llvm;
    Names defined,missing,indirect;
    std::map<std::string,Names> parents;
    for (auto &function:module) {
      if (function.isIntrinsic()) continue;
      std::string name=function.getName().str();
      (function.isDeclaration()?missing:defined).insert(name);
      for (auto &instruction:instructions(function))
        if (auto *call=dyn_cast<CallBase>(&instruction)) {
          if (auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases())) {
            if (!target->isIntrinsic()) parents[target->getName().str()].insert(name);
          } else if (!call->isInlineAsm()) indirect.insert(name);
        }
    }
    auto ancestors=[&](Names seeds) {
      std::vector<std::string> work(seeds.begin(),seeds.end());
      while (!work.empty()) {
        std::string name=std::move(work.back());work.pop_back();
        for (const auto &parent:parents[name])
          if (seeds.insert(parent).second) work.push_back(parent);
      }
      return seeds;
    };
    auto unavailable=ancestors(std::move(missing));
    auto unresolved=ancestors(std::move(indirect));
    AssemblyClosureSnapshot result;
    for (const auto &name:image) {
      std::string barrier=!defined.count(name)?"no_root_ir_body":
          unavailable.count(name)?"closure_reaches_unavailable_body":
          unresolved.count(name)?"closure_reaches_unresolved_indirect_call":
          "closed_direct_graph_unverified";
      ++result.counts[barrier];result.barriers.emplace(name,std::move(barrier));
    }
    return result;
  }
  llvm::json::Object compare(const AssemblyClosureSnapshot &after) const {
    using namespace llvm;
    auto countsJSON=[](const auto &counts) {
      json::Object result;
      for (const auto &[name,count]:counts) result[name]=count;
      return result;
    };
    json::Array transitions;
    unsigned left=0,entered=0;
    for (const auto &[name,before]:barriers) {
      const auto &next=after.barriers.at(name);
      if (before==next) continue;
      left+=before=="closure_reaches_unavailable_body";
      entered+=next=="closure_reaches_unavailable_body";
      transitions.push_back(json::Object{{"function",name},{"before",before},{"after",next}});
    }
    return json::Object{{"schema",1},{"image_functions",barriers.size()},
        {"graph","M2 direct calls; inline assembly observations are separate"},
        {"before",countsJSON(counts)},{"after",countsJSON(after.counts)},
        {"left_closure_reaches_unavailable_body",left},
        {"entered_closure_reaches_unavailable_body",entered},
        {"admission_measured",false},{"closure_complete_admission_measured",false},
        {"transitions",std::move(transitions)}};
  }
};
} // namespace asm_lifter
