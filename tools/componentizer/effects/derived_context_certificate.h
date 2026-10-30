// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "derived_resource_summary.h"
#include <optional>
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
   auto state=[&](const std::set<std::string> &tokens,bool disabled) {
    J::Object held;for(auto &t:tokens)held[t]=1;
    return J::Object{{"kind",kind[k]},{"sleepable",k==0},{"irq_disabled",disabled},{"held",std::move(held)}};
   };
   J::Array declarations,blocks;
   for(auto &[token,expression]:s.expressions) {
    auto resource=resourceKind(expression);
    if(resource=="spin" && s.irqShared.count(token))resource="spin_irq";
    declarations.push_back(J::Object{{"name",token},{"object",token},{"kind",resource.str()}});
   }
   // A source join can be reached with either IRQ state. Keep both finite
   // analysis states instead of inventing one common state or losing a path.
   using Point=std::pair<unsigned,bool>;
   std::map<unsigned,const ResourceBlock *> graph;
   for(auto &b:s.blocks)graph[b.id]=&b;
   std::vector<Point> ordered{{entry,bool(irq)}};
   std::map<Point,unsigned> ids{{ordered.front(),0}};
   std::vector<bool> after;
   std::optional<bool> exitIRQ;
   for(size_t i=0;i<ordered.size();i++) {
    auto [id,disabled]=ordered[i];auto *b=graph.at(id);
    for(auto &a:b->actions) {
     if(a.kind==ResourceAction::DisableIrqs)disabled=true;
     if(a.kind==ResourceAction::EnableIrqs)disabled=false;
    }
    after.push_back(disabled);
    if(b->successors.empty() && !exitIRQ)exitIRQ=disabled;
    for(auto next:b->successors) {
     Point point{next,disabled};
     if(ids.emplace(point,ordered.size()).second)ordered.push_back(point);
    }
   }
   // Differing return IRQ states remain in the graph. The common checker
   // rejects a return that disagrees with this declared result.
   bool returnedIRQ=exitIRQ.value_or(bool(irq));
   std::set<std::string> exit=s.flow.required;
   for(auto &t:s.flow.released)exit.erase(t);
   exit.insert(s.flow.acquired.begin(),s.flow.acquired.end());
   for(size_t i=0;i<ordered.size();i++) {
    auto [id,disabled]=ordered[i];auto *b=graph.at(id);
    J::Array steps,successors;
    for(auto &a:b->actions) {
     if(a.kind==ResourceAction::Exclude)continue; // solver checks its absence
     const char *operation=a.kind==ResourceAction::Acquire?"acquire":a.kind==ResourceAction::Release?"release":
      a.kind==ResourceAction::Require?"use":a.kind==ResourceAction::RequireIrqsDisabled?"require_irqs_disabled":
      a.kind==ResourceAction::RequireIrqsEnabled?"require_irqs_enabled":
      a.kind==ResourceAction::DisableIrqs?"disable_irq":a.kind==ResourceAction::EnableIrqs?"enable_irq":"sleep";
     J::Object step{{"operation",operation}};
     if(a.kind==ResourceAction::Acquire || a.kind==ResourceAction::Release || a.kind==ResourceAction::Require)
      step["resource"]=a.resource;
     steps.push_back(std::move(step));
    }
    for(auto next:b->successors)successors.push_back(ids.at({next,after[i]}));
    blocks.push_back(J::Object{{"before",state(s.flow.before.at(b->id),disabled)},{"steps",std::move(steps)},{"successors",std::move(successors)}});
   }
   auto before=state(s.flow.required,bool(irq)),returned=state(exit,returnedIRQ);
   // Hardware/source bindings do not confer inferred lock ownership. A
   // nonempty inferred entry requirement must be discharged by a caller;
   // it cannot be assumed at a source root by copying the callee state.
   result.push_back(J::Object{{"resources",std::move(declarations)},
    {"functions",J::Array{J::Object{{"name",name},{"before",J::Object(before)},{"after",J::Object(returned)},{"blocks",std::move(blocks)}}}},
    {"entries",J::Array{J::Object{{"function",0},{"before",roots&(1U<<k)?state({},bool(irq)):state(s.flow.required,bool(irq))},
      {"after",roots&(1U<<k)?state({},returnedIRQ):state(exit,returnedIRQ)}}}}});
  }
 }
 return result;
}
} // namespace ebpfos::contexts
