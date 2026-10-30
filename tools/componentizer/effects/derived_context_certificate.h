// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "derived_resource_summary.h"
namespace ebpfos::contexts {
// Emit the existing P7 checker's data format. This only derives metadata;
// actual code loading and the C context checker decide link admission.
inline J::Array contextCertificates(const ResourceSummary &s,unsigned entry,const std::string &name,unsigned contexts,unsigned roots) {
 J::Array result;
 if(!s.flow.complete)return result;
 for(auto &[token,expression]:s.expressions)if(resourceKind(expression)=="unresolved")return result;
 for(unsigned k=0;k<5;k++)if(contexts&(1U<<k)) {
  const char *kind[]={"task","softirq","hardirq","nmi","boot"};
  // Source bindings describe the context kind, not arbitrary permission to
  // block. Boot starts non-sleepable. Both possible IRQ states are checked
  // for task, softirq and boot entries; hard IRQ and NMI enter IRQ-off.
  for(unsigned irq=(k==2 || k==3);irq<2;irq++) {
   auto state=[&](const std::set<std::string> &tokens) {
    J::Object held;for(auto &t:tokens)held[t]=1;
    return J::Object{{"kind",kind[k]},{"sleepable",k==0},{"irq_disabled",bool(irq)},{"held",std::move(held)}};
   };
   J::Array declarations,blocks;
   for(auto &[token,expression]:s.expressions) {
    auto resource=resourceKind(expression);
    if(resource=="spin" && contexts&(4U|8U))resource="spin_irq";
    declarations.push_back(J::Object{{"name",token},{"object",token},{"kind",resource.str()}});
   }
   std::vector<const ResourceBlock *> ordered;std::map<unsigned,unsigned> ids;
   for(auto &b:s.blocks)if(b.id==entry)ordered.push_back(&b);
   for(auto &b:s.blocks)if(b.id!=entry && s.flow.before.count(b.id))ordered.push_back(&b);
   for(unsigned i=0;i<ordered.size();i++)ids[ordered[i]->id]=i;
   if(ordered.empty())continue;
   std::set<std::string> exit=s.flow.required;
   for(auto &t:s.flow.released)exit.erase(t);
   exit.insert(s.flow.acquired.begin(),s.flow.acquired.end());
   for(auto *b:ordered) {
    J::Array steps,successors;
    // The source may_sleep marker is conservative across paths. It is an
    // entry precondition, never an operation inserted into the kernel body.
    if(b->id==entry && s.flow.maySleep)steps.push_back(J::Object{{"operation","sleep"}});
    for(auto &a:b->actions) {
     if(a.kind==ResourceAction::Exclude)continue; // solver checks its absence
     const char *operation=a.kind==ResourceAction::Acquire?"acquire":a.kind==ResourceAction::Release?"release":
      a.kind==ResourceAction::Require?"use":"sleep";
     J::Object step{{"operation",operation}};
     if(a.kind!=ResourceAction::Sleep)step["resource"]=a.resource;
     steps.push_back(std::move(step));
    }
    for(auto next:b->successors)successors.push_back(ids.at(next));
    blocks.push_back(J::Object{{"before",state(s.flow.before.at(b->id))},{"steps",std::move(steps)},{"successors",std::move(successors)}});
   }
   auto before=state(s.flow.required),after=state(exit);
   // Hardware/source bindings do not confer inferred lock ownership. A
   // nonempty inferred entry requirement must be discharged by a caller;
   // it cannot be assumed at a source root by copying the callee state.
   result.push_back(J::Object{{"resources",std::move(declarations)},
    {"functions",J::Array{J::Object{{"name",name},{"before",J::Object(before)},{"after",J::Object(after)},{"blocks",std::move(blocks)}}}},
    {"entries",J::Array{J::Object{{"function",0},{"before",roots&(1U<<k)?state({}):state(s.flow.required)},
      {"after",roots&(1U<<k)?state({}):state(exit)}}}}});
  }
 }
 return result;
}
} // namespace ebpfos::contexts
