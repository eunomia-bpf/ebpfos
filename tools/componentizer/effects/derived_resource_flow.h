// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Must-held resource analysis over a complete source CFG. This is a finite
// metadata analysis for link contracts, never a function-selection screen.
#include <algorithm>
#include <deque>
#include <map>
#include <set>
#include <string>
#include <vector>
namespace ebpfos::contexts {
struct ResourceAction {
 enum Kind { Acquire, Release, Require, Exclude, Sleep, RequireIrqsDisabled, RequireIrqsEnabled, Unknown } kind;
 std::string resource;
 // A get-reference action requires its parent before acquiring the new token.
 std::string parent;
};
// One resource-state transfer shared by inference, observations and exports.
inline void transferResource(std::set<std::string> &held,const ResourceAction &a) {
 if(a.kind==ResourceAction::Acquire)held.insert(a.resource);
 else if(a.kind==ResourceAction::Release)held.erase(a.resource);
 else if(a.kind==ResourceAction::Unknown)held.clear();
}
struct ResourceBlock {
 unsigned id;
 std::vector<ResourceAction> actions;
 std::vector<unsigned> successors;
};
struct ResourceFlow {
 std::set<std::string> required, excluded, acquired, released, invalidated, touched;
 std::map<unsigned,std::set<std::string>> before, after;
 std::vector<std::string> errors;
 bool maySleep=false, complete=true;
 bool requiresIrqsDisabled=false, requiresIrqsEnabled=false;
};
inline std::set<std::string> intersection(const std::set<std::string> &a,const std::set<std::string> &b) {
 std::set<std::string> result;
 std::set_intersection(a.begin(),a.end(),b.begin(),b.end(),std::inserter(result,result.end()));return result;
}
inline ResourceFlow resourceFlow(const std::vector<ResourceBlock> &blocks,unsigned entry) {
 ResourceFlow result;
 std::map<unsigned,const ResourceBlock *> graph;
 for(auto &block:blocks) {
  if(!graph.emplace(block.id,&block).second)result.errors.push_back("duplicate source block");
  for(auto &a:block.actions) {
   if(a.resource.empty() && a.kind!=ResourceAction::Sleep && a.kind!=ResourceAction::Unknown &&
      a.kind!=ResourceAction::RequireIrqsDisabled && a.kind!=ResourceAction::RequireIrqsEnabled)
    result.errors.push_back("source resource identity unavailable");
   if(!a.resource.empty())result.touched.insert(a.resource);
   if(!a.parent.empty())result.touched.insert(a.parent);
  }
 }
 if(!graph.count(entry))result.errors.push_back("missing source entry block");
 for(auto &block:blocks)for(auto next:block.successors)
  if(!graph.count(next))result.errors.push_back("missing source successor");
 if(!result.errors.empty()){result.complete=false;return result;}
 std::set<unsigned> reachable;std::map<unsigned,std::vector<unsigned>> incoming;
 std::deque<unsigned> work{entry};reachable.insert(entry);
 while(!work.empty()) {
  unsigned id=work.front();work.pop_front();
  for(auto next:graph.at(id)->successors) {
   incoming[next].push_back(id);
   if(reachable.insert(next).second)work.push_back(next);
  }
 }
 auto transfer=[](std::set<std::string> held,const ResourceBlock &block) {
  for(auto &a:block.actions)transferResource(held,a);
  return held;
 };
 // Infer entry requirements by repeated must analysis. Each outer pass adds
 // a resource to a finite set; each inner pass descends a finite set lattice.
 // A loop is analyzed to closure rather than unrolled to a fixed depth.
 while(true) {
  for(auto id:reachable) {
   result.before[id]=id==entry?result.required:result.touched;
   result.after[id]=transfer(result.before[id],*graph.at(id));
  }
  bool changed=true;
  while(changed) {
   changed=false;
   for(auto id:reachable) {
    auto held=id==entry?result.required:result.touched;
    for(auto from:incoming[id])held=intersection(held,result.after.at(from));
    auto after=transfer(held,*graph.at(id));
    if(held!=result.before.at(id) || after!=result.after.at(id)) {
     result.before[id]=std::move(held);result.after[id]=std::move(after);changed=true;
    }
   }
  }
  auto required=result.required;
  for(auto id:reachable) {
   auto held=result.before.at(id);
   for(auto &a:graph.at(id)->actions) {
    if(a.kind==ResourceAction::Require || a.kind==ResourceAction::Release)
     if(!held.count(a.resource))required.insert(a.resource);
    if(a.kind==ResourceAction::Acquire && !a.parent.empty() && !held.count(a.parent))required.insert(a.parent);
    transferResource(held,a);
   }
  }
  if(required==result.required)break;
  result.required=std::move(required);
 }
 std::set<std::string> exitState;bool hasExit=false;
 for(auto id:reachable) {
  auto held=result.before.at(id);
  for(auto from:incoming[id])if(result.after.at(from)!=held)
   result.errors.push_back("source join has different resource states");
  for(auto &a:graph.at(id)->actions) {
   switch(a.kind) {
   case ResourceAction::Acquire:
    if(held.count(a.resource))result.errors.push_back("resource acquired while held: "+a.resource);
    if(!a.parent.empty() && !held.count(a.parent))result.errors.push_back("reference parent not held: "+a.parent);
    break;
   case ResourceAction::Release:
    if(!held.count(a.resource))result.errors.push_back("release without ownership: "+a.resource);
    break;
   case ResourceAction::Require:
    if(!held.count(a.resource))result.errors.push_back("required resource unavailable: "+a.resource);
    break;
   case ResourceAction::Exclude:
    result.excluded.insert(a.resource);
    if(held.count(a.resource))result.errors.push_back("excluded resource held: "+a.resource);
    break;
   case ResourceAction::Sleep:result.maySleep=true;break;
   case ResourceAction::RequireIrqsDisabled:result.requiresIrqsDisabled=true;break;
   case ResourceAction::RequireIrqsEnabled:result.requiresIrqsEnabled=true;break;
   case ResourceAction::Unknown:result.errors.push_back("source effect unresolved");break;
   }
   transferResource(held,a);
  }
  if(graph.at(id)->successors.empty()) {
   if(hasExit && held!=exitState)result.errors.push_back("source returns have different resource effects");
   else {exitState=held;hasExit=true;}
  }
 }
 if(!hasExit)result.errors.push_back("no source return state");
 if(hasExit) {
  std::set_difference(exitState.begin(),exitState.end(),result.required.begin(),result.required.end(),std::inserter(result.acquired,result.acquired.end()));
  std::set_difference(result.required.begin(),result.required.end(),exitState.begin(),exitState.end(),std::inserter(result.released,result.released.end()));
 }
 // The must analysis starts each touched non-required token absent. Retain
 // that negative precondition: a balanced local acquisition cannot otherwise
 // be summarized as safe for a caller already holding the same resource.
 std::set_difference(result.touched.begin(),result.touched.end(),result.required.begin(),result.required.end(),
  std::inserter(result.excluded,result.excluded.end()));
 for(auto &token:result.required)if(result.excluded.count(token))
  result.errors.push_back("contradictory source entry requirements: "+token);
 // Keep every release, even when reacquisition restores the exit set. The
 // P7/F7 consumer must not mistake balance for continuous borrowed lifetime.
 for(auto id:reachable)for(auto &a:graph.at(id)->actions)
  if(a.kind==ResourceAction::Release)result.invalidated.insert(a.resource);
 std::sort(result.errors.begin(),result.errors.end());
 result.errors.erase(std::unique(result.errors.begin(),result.errors.end()),result.errors.end());
 result.complete=result.errors.empty();return result;
}
} // namespace ebpfos::contexts
