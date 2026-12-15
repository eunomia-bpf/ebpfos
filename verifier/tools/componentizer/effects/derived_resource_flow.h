// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../../../../tools/componentizer/native_set/derived_resource_flow.h"

namespace ebpfos::contexts {
// Metadata inference computes the must-held sets. The standalone checker also
// requires compatible paths and checks each effect against its incoming state.
inline ResourceFlow checkedResourceFlow(const std::vector<ResourceBlock> &blocks,unsigned entry) {
 auto result=resourceFlow(blocks,entry);
 if(!result.complete)return result;
 const std::set<std::string> *exitState=nullptr;
 for(const auto &block:blocks) {
  for(const auto &a:block.actions) {
   if(a.resource.empty() && a.kind!=ResourceAction::Sleep && a.kind!=ResourceAction::Unknown &&
      a.kind!=ResourceAction::RequireIrqsDisabled && a.kind!=ResourceAction::RequireIrqsEnabled &&
      a.kind!=ResourceAction::DisableIrqs && a.kind!=ResourceAction::EnableIrqs)
    result.errors.push_back("source resource identity unavailable");
  }
  auto before=result.before.find(block.id);
  if(before==result.before.end())continue;
  const auto &after=result.after.at(block.id);
  for(auto next:block.successors)if(after!=result.before.at(next))
   result.errors.push_back("source join has different resource states");
  auto held=before->second;
  for(const auto &a:block.actions) {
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
    if(held.count(a.resource))result.errors.push_back("excluded resource held: "+a.resource);
    break;
   case ResourceAction::Sleep:case ResourceAction::RequireIrqsDisabled:
   case ResourceAction::RequireIrqsEnabled:case ResourceAction::DisableIrqs:
   case ResourceAction::EnableIrqs:break;
   case ResourceAction::Unknown:result.errors.push_back("source effect unresolved");break;
   }
   transferResource(held,a);
  }
  if(block.successors.empty()) {
   if(exitState && after!=*exitState)result.errors.push_back("source returns have different resource effects");
   else exitState=&after;
  }
 }
 if(!exitState)result.errors.push_back("no source return state");
 std::sort(result.errors.begin(),result.errors.end());
 result.errors.erase(std::unique(result.errors.begin(),result.errors.end()),result.errors.end());
 result.complete=result.errors.empty();return result;
}
} // namespace ebpfos::contexts
