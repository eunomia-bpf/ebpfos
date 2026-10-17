// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "clang/AST/Attr.h"
#include "clang/Analysis/CFG.h"
#include "llvm/Support/JSON.h"
#include <functional>
#include <map>
#include <deque>
#include <limits>
#include <vector>

namespace ebpfos::native_set {
// This is a conservative source summary, not a verifier or a new pointer
// fact. Only an independently matched stock scope can establish local RCU.
// An opaque call can change context, so protection is forgotten after it.
struct SourceRcuCalls {
  llvm::json::Array calls;
  std::map<const clang::Stmt *,bool> protection;
};
inline SourceRcuCalls sourceRcuCalls(clang::FunctionDecl *function,
    const std::function<int(const clang::FunctionDecl *)> &scopeEffect) {
  using namespace clang;
  CFG::BuildOptions options;
  options.setAllAlwaysAdd();
  auto cfg=CFG::buildCFG(function,function->getBody(),
      &function->getASTContext(),options);
  SourceRcuCalls result;
  if(!cfg)return result;
  constexpr unsigned unseen=std::numeric_limits<unsigned>::max();
  std::vector<unsigned> incoming(cfg->getNumBlockIDs(),unseen);
  std::deque<const CFGBlock *> pending;
  incoming[cfg->getEntry().getBlockID()]=0;
  pending.push_back(&cfg->getEntry());
  auto transfer=[&](const CFGBlock *block,unsigned depth,auto visit) {
    for(auto &element:*block)if(auto statement=element.getAs<CFGStmt>()) {
      visit(statement->getStmt(),depth);
      if(auto *call=dyn_cast<CallExpr>(statement->getStmt())) {
        auto *callee=call->getDirectCallee();
        int effect=callee?scopeEffect(callee):0;
        if(effect>0)++depth;
        else if(effect<0)depth=depth?depth-1:0;
        else depth=0;
      } else if(isa<AsmStmt>(statement->getStmt()))depth=0;
    }
    return depth;
  };
  while(!pending.empty()) {
    auto *block=pending.front();pending.pop_front();
    unsigned depth=transfer(block,incoming[block->getBlockID()],
        [](const Stmt *,unsigned){});
    for(auto next:block->succs())if(auto *successor=next.getReachableBlock()) {
      auto &value=incoming[successor->getBlockID()];
      if(value==unseen || depth<value) {value=depth;pending.push_back(successor);}
    }
  }
  // Include unreachable calls as unproven too: their source entry duties must
  // not disappear merely because this compiler folded a path.
  std::map<const CallExpr *,unsigned> calls;
  for(auto *block:*cfg) {
    bool reachable=incoming[block->getBlockID()]!=unseen;
    transfer(block,reachable?incoming[block->getBlockID()]:0,
      [&](const Stmt *statement,unsigned depth){
        result.protection[statement]=reachable && depth>0;
        if(auto *call=dyn_cast<CallExpr>(statement))calls[call]=reachable?depth:0;
      });
  }
  for(auto &[call,depth]:calls)if(auto *callee=call->getDirectCallee()) {
    auto *label=callee->getAttr<AsmLabelAttr>();
    result.calls.push_back(llvm::json::Object{
        {"callee",label?label->getLabel().str():callee->getNameAsString()},
        {"local_rcu_held",depth>0}});
  }
  return result;
}
} // namespace ebpfos::native_set
