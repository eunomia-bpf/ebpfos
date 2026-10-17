// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "clang/AST/Attr.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Analysis/CFG.h"
#include "llvm/Support/JSON.h"
#include <functional>
#include <map>
#include <deque>
#include <limits>
#include <vector>

namespace ebpfos::native_set {
// A source-defined helper can preserve the incoming scope without exposing
// its implementation at each caller. Prove balanced scopes on every CFG edge
// and exclude opaque calls, assembly and writes outside automatic variables.
// This grants no pointer fact; the emitted calls still use stock checking.
struct SourceRcuPreservation {
  std::map<const clang::FunctionDecl *,int> summaries;
  bool preserves(const clang::FunctionDecl *callee,
      const std::function<int(const clang::FunctionDecl *)> &primitive) {
    using namespace clang;
    auto *definition=callee->getDefinition();
    // A separately callable helper can be replaced independently. Its body
    // alone cannot promise preservation for future versions. Summarize only
    // forced-inline source definitions, whose operations belong to this body.
    if(!definition || definition->getASTContext().getLangOpts().CPlusPlus ||
        definition->getStorageClass()!=SC_Static || !definition->isInlineSpecified() ||
        !definition->hasAttr<AlwaysInlineAttr>() || definition->hasAttr<NoInlineAttr>() ||
        definition->hasAttr<OptimizeNoneAttr>() ||
        definition->hasAttr<WeakAttr>() || definition->hasAttr<WeakRefAttr>() ||
        definition->hasAttr<AliasAttr>() || definition->hasAttr<IFuncAttr>())return false;
    auto [entry,fresh]=summaries.emplace(definition,0);
    if(!fresh)return entry->second>0; // Recursive or previously unproven.
    struct Writes:RecursiveASTVisitor<Writes> {
      const FunctionDecl *owner;bool safe=true;
      explicit Writes(const FunctionDecl *f):owner(f){}
      bool local(const Expr *e) {
        auto *reference=dyn_cast<DeclRefExpr>(e->IgnoreParenImpCasts());
        auto *variable=reference?dyn_cast<VarDecl>(reference->getDecl()):nullptr;
        return variable && variable->hasLocalStorage() &&
            variable->getDeclContext()==owner;
      }
      bool VisitBinaryOperator(BinaryOperator *op) {
        if(op->isAssignmentOp() && !local(op->getLHS()))safe=false;return safe;
      }
      bool VisitUnaryOperator(UnaryOperator *op) {
        if(op->isIncrementDecrementOp() && !local(op->getSubExpr()))safe=false;return safe;
      }
      bool VisitAsmStmt(AsmStmt *){safe=false;return false;}
      bool VisitAtomicExpr(AtomicExpr *){safe=false;return false;}
      bool VisitVarDecl(VarDecl *variable) {
        // C cleanup calls and fixed-register variables carry implicit
        // effects beyond the ordinary expressions summarized here.
        if(variable->hasAttr<CleanupAttr>() || variable->hasAttr<AsmLabelAttr>())safe=false;
        return safe;
      }
    } writes(definition);
    writes.TraverseStmt(definition->getBody());if(!writes.safe)return false;
    CFG::BuildOptions options;options.setAllAlwaysAdd();options.AddImplicitDtors=true;
    auto cfg=CFG::buildCFG(const_cast<FunctionDecl *>(definition),definition->getBody(),
        &definition->getASTContext(),options);
    if(!cfg)return false;
    std::map<unsigned,unsigned> incoming;std::deque<const CFGBlock *> pending;
    incoming[cfg->getEntry().getBlockID()]=0;pending.push_back(&cfg->getEntry());
    while(!pending.empty()) {
      auto *block=pending.front();pending.pop_front();unsigned depth=incoming.at(block->getBlockID());
      for(auto &element:*block)if(auto statement=element.getAs<CFGStmt>())
        if(auto *call=dyn_cast<CallExpr>(statement->getStmt())) {
          auto *target=call->getDirectCallee();if(!target)return false;
          int effect=primitive(target);
          if(effect==1)++depth;
          else if(effect==-1){if(!depth)return false;--depth;}
          else if(!preserves(target,primitive))return false;
        }
      if(block==&cfg->getExit() && depth)return false;
      for(auto next:block->succs())if(auto *successor=next.getReachableBlock()) {
        auto [value,inserted]=incoming.emplace(successor->getBlockID(),depth);
        // Different depths, including unbounded cycles, remain unproven.
        if(!inserted && value->second!=depth)return false;
        if(inserted)pending.push_back(successor);
      }
    }
    entry->second=1;return true;
  }
};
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
  options.AddImplicitDtors=true;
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
        if(effect==1)++depth;
        else if(effect==-1)depth=depth?depth-1:0;
        else if(effect!=2)depth=0;
      } else if(isa<AsmStmt>(statement->getStmt()))depth=0;
    } else if(element.getKind()==CFGElement::CleanupFunction ||
              element.getAs<CFGImplicitDtor>())depth=0;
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
