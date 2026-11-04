// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../../../../tools/componentizer/native_set/derived_resource_summary.h"
#include "../../../../tools/componentizer/discovery/binding_domains.h"
#include <optional>
#include <llvm/Support/KnownBits.h>
#include <tuple>
namespace ebpfos::contexts {
// KnownBits supplies the integer domain. Unsupported expressions stay unknown;
// this is source fact propagation, never an executable-code interpreter.
using ScalarEnvironment=std::map<std::string,llvm::KnownBits>;
struct ScalarBits {llvm::KnownBits bits;bool sign=false;};
inline std::optional<bool> scalarTruth(const llvm::KnownBits &v) {
 if(!v.One.isZero())return true;
 if(v.isZero())return false;
 return {};
}
inline llvm::KnownBits scalarConvert(const ScalarBits &v,ScalarType type) {
 if(type.boolean) {
  llvm::KnownBits result(type.bits);result.Zero.setBitsFrom(1);
  if(auto truth=scalarTruth(v.bits)){if(*truth)result.One.setBit(0);else result.Zero.setBit(0);}
  return result;
 }
 return v.sign?v.bits.sextOrTrunc(type.bits):v.bits.zextOrTrunc(type.bits);
}
inline std::optional<ScalarBits> scalarBits(const J::Value &v,const ScalarEnvironment &values,
 const std::map<std::string,ScalarType> &types,bool disabled) {
 auto *o=v.getAsObject();if(!o)return {};
 auto root=o->getString("root");
 if(root=="scalar_cell")if(auto cell=o->getString("cell")) {
  auto type=types.find(cell->str());if(type==types.end())return {};
  auto found=values.find(cell->str());
  return ScalarBits{found==values.end()?llvm::KnownBits(type->second.bits):found->second,type->second.sign};
 }
 auto type=scalarType(o->getObject("type"));if(!type.bits)return {};
 ScalarBits unknown{llvm::KnownBits(type.bits),type.sign};
 if(auto constant=o->getString("constant"))
  return ScalarBits{llvm::KnownBits::makeConstant(llvm::APInt(type.bits,*constant,10)),type.sign};
 auto cell=scalarCell(v);
 if(auto found=values.find(cell);!cell.empty() && found!=values.end())return ScalarBits{found->second,type.sign};
 if(root=="irq_flags" && type.bits==64) {
  if(disabled)unknown.bits.Zero.setBit(9);else unknown.bits.One.setBit(9);
  return unknown;
 }
 auto operand=[&](llvm::StringRef key)->std::optional<ScalarBits> {
  auto *value=o->get(key);return value?scalarBits(*value,values,types,disabled):std::nullopt;
 };
 auto boolean=[&](std::optional<bool> truth) {
  ScalarBits result{llvm::KnownBits(type.bits),type.sign};result.bits.Zero.setBitsFrom(1);
  if(truth){if(*truth)result.bits.One.setBit(0);else result.bits.Zero.setBit(0);}
  return result;
 };
 if(root=="cast")if(auto value=operand("operand"))return ScalarBits{scalarConvert(*value,type),type.sign};
 if(root=="conditional") {
  auto condition=operand("condition");
  auto truth=condition?scalarTruth(condition->bits):std::nullopt;
  if(truth) {
   auto selected=operand(*truth?"true_value":"false_value");
   return selected?ScalarBits{scalarConvert(*selected,type),type.sign}:unknown;
  }
  auto yes=operand("true_value"),no=operand("false_value");
  if(!yes || !no)return unknown;
  return ScalarBits{scalarConvert(*yes,type).intersectWith(scalarConvert(*no,type)),type.sign};
 }
 auto op=o->getString("operation");
 if(root=="unary")if(auto value=operand("operand")) {
  if(op=="!"){auto truth=scalarTruth(value->bits);return boolean(truth?std::optional<bool>(!*truth):std::nullopt);}
  if(op=="~") {auto bits=scalarConvert(*value,type);std::swap(bits.Zero,bits.One);return ScalarBits{std::move(bits),type.sign};}
  if(op=="+")return ScalarBits{scalarConvert(*value,type),type.sign};
 }
 if(root=="binary") {
  auto left=operand("left"),right=operand("right");if(!left || !right)return unknown;
  if(op==",")return ScalarBits{scalarConvert(*right,type),type.sign};
  if(op=="&&" || op=="||") {
   auto a=scalarTruth(left->bits),b=scalarTruth(right->bits);
   if(op=="&&" && ((a && !*a) || (b && !*b)))return boolean(false);
   if(op=="||" && ((a && *a) || (b && *b)))return boolean(true);
   return boolean(a && b?std::optional<bool>(op=="&&"?*a && *b:*a || *b):std::nullopt);
  }
  if(op=="<" || op=="<=" || op==">" || op==">=") {
   // Clang records the usual arithmetic conversions on the operands.
   // The comparison's int result type is not their common precision/sign.
   auto *lhs=o->getObject("left"),*rhs=o->getObject("right");
   auto *a=lhs?lhs->getObject("type"):nullptr,*b=rhs?rhs->getObject("type"):nullptr;
   if(!a || !b || !a->getBoolean("signed").has_value() || !b->getBoolean("signed").has_value() ||
      left->bits.getBitWidth()!=right->bits.getBitWidth() || left->sign!=right->sign)return unknown;
   const auto &x=left->bits,&y=right->bits;std::optional<bool> truth;
   if(op=="<")truth=left->sign?llvm::KnownBits::slt(x,y):llvm::KnownBits::ult(x,y);
   if(op=="<=")truth=left->sign?llvm::KnownBits::sle(x,y):llvm::KnownBits::ule(x,y);
   if(op==">")truth=left->sign?llvm::KnownBits::sgt(x,y):llvm::KnownBits::ugt(x,y);
   if(op==">=")truth=left->sign?llvm::KnownBits::sge(x,y):llvm::KnownBits::uge(x,y);
   return boolean(truth);
  }
  if(op=="&" || op=="|" || op=="^") {
   auto a=scalarConvert(*left,type),b=scalarConvert(*right,type);
   return ScalarBits{op=="&"?a&b:op=="|"?a|b:a^b,type.sign};
  }
  // C unsigned addition/subtraction wraps at the promoted expression width.
  // Do not infer a signed no-overflow premise from the eventual destination.
  if(o->getObject("type")->getBoolean("signed")==false && (op=="+" || op=="-")) {
   auto a=scalarConvert(*left,type),b=scalarConvert(*right,type);
   return ScalarBits{llvm::KnownBits::computeForAddSub(op=="+",false,a,b),false};
  }
  // C promotes each shift operand separately. Retain the RHS precision;
  // truncating it to the LHS width could turn an invalid count into zero.
  // LLVM's shift transfer can discard poison amounts, so first establish
  // that every represented C count is nonnegative and below the LHS width.
  if(o->getObject("type")->getBoolean("signed")==false && (op=="<<" || op==">>")) {
   auto *rhs=o->getObject("right");auto *rhsType=rhs?rhs->getObject("type"):nullptr;
   if(!rhsType || !rhsType->getBoolean("signed").has_value() ||
      (right->sign && !right->bits.isNonNegative()) ||
      right->bits.getMaxValue().getLimitedValue()>=type.bits)return unknown;
   auto a=scalarConvert(*left,type);
   return ScalarBits{op=="<<"?llvm::KnownBits::shl(a,right->bits):llvm::KnownBits::lshr(a,right->bits),false};
  }
  if(op=="==" || op=="!=") {
   // C promotes narrow integers before comparison. The result type gives
   // the target's int width; larger operands retain their common width.
   unsigned width=std::max({type.bits,left->bits.getBitWidth(),right->bits.getBitWidth()});
   ScalarType common{width,false,false};auto a=scalarConvert(*left,common),b=scalarConvert(*right,common);
   std::optional<bool> equal;
   if(a.Zero.intersects(b.One) || a.One.intersects(b.Zero))equal=false;
   else if(a.isConstant() && b.isConstant())equal=a.getConstant()==b.getConstant();
   return boolean(equal?std::optional<bool>(op=="=="?*equal:!*equal):std::nullopt);
  }
 }
 return unknown;
}
// Emit the existing P7 checker's data format. This only derives metadata;
// actual code loading and the C context checker decide link admission.
inline J::Array contextCertificates(const ResourceSummary &s,unsigned entry,const std::string &name,unsigned stateMask,unsigned rootStates) {
 J::Array result;
 if(!s.flow.complete)return result;
 for(auto &[token,expression]:s.expressions)if(resourceKind(expression)=="unresolved")return result;
 // The shared kind table owns the layout: state bit = 2*kind + sleepable.
 for(unsigned context=0;context<2*binding_domains::sourceKindCount;context++)if(stateMask&(1U<<context)) {
  unsigned k=context/2;bool sleepable=context%2;
  // Kind and sleepability are independent recorded facts. Unknown permission
  // retains both alternatives. Both IRQ states are checked for task, softirq
  // and boot entries; hard IRQ and NMI enter IRQ-off in this context model.
  unsigned hardIrq=binding_domains::contextKind("hardirq")|binding_domains::contextKind("nmi");
  for(unsigned irq=((1U<<k)&hardIrq)!=0;irq<2;irq++) {
   auto state=[&](const std::set<std::string> &tokens,bool disabled) {
    J::Object held;for(auto &t:tokens)held[t]=1;
    return J::Object{{"kind",binding_domains::sourceKinds[k]},{"sleepable",sleepable},{"irq_disabled",disabled},{"held",std::move(held)}};
   };
   J::Array declarations,blocks;
   for(auto &[token,expression]:s.expressions) {
    auto resource=resourceKind(expression);
    if(resource=="spin" && s.irqShared.count(token))resource="spin_irq";
    declarations.push_back(J::Object{{"name",token},{"object",token},{"kind",resource.str()}});
   }
   // A source join can be reached with either IRQ state. Keep both finite
   // analysis states instead of inventing one common state or losing a path.
   struct Point {unsigned block;bool disabled;ScalarEnvironment values;};
   auto key=[](const Point &p){return std::make_pair(p.block,p.disabled);};
   std::map<unsigned,const ResourceBlock *> graph;
   for(auto &b:s.blocks)graph[b.id]=&b;
   std::map<std::pair<unsigned,size_t>,std::vector<const ScalarAssignment *>> assignments;
   for(auto &a:s.scalarAssignments)assignments[{a.block,a.action}].push_back(&a);
   std::vector<Point> ordered{{entry,bool(irq),{}}};
   std::map<std::pair<unsigned,bool>,unsigned> ids{{key(ordered.front()),0}};
   std::vector<std::vector<unsigned>> successors(1);
   std::deque<unsigned> pending{0};std::vector<bool> queued{true};
   std::optional<bool> exitIRQ;
   while(!pending.empty()) {
    unsigned i=pending.front();pending.pop_front();queued[i]=false;
    auto point=ordered[i];auto *b=graph.at(point.block);
    for(size_t j=0;j<=b->actions.size();j++) {
     if(auto found=assignments.find({b->id,j});found!=assignments.end())for(auto *a:found->second) {
      // Bare pointer arguments carry no private-storage or alias premise.
      // Only a source call bound to proved private storage can retain facts.
      if(s.scalarTypes.at(a->target).borrowed){point.values.erase(a->target);continue;}
      auto value=scalarBits(a->value,point.values,s.scalarTypes,point.disabled);
      if(!value){point.values.erase(a->target);continue;}
      auto bits=scalarConvert(*value,s.scalarTypes.at(a->target));
      if(bits.isUnknown())point.values.erase(a->target);else point.values.insert_or_assign(a->target,std::move(bits));
     }
     if(j<b->actions.size()) {
      if(b->actions[j].kind==ResourceAction::DisableIrqs)point.disabled=true;
      if(b->actions[j].kind==ResourceAction::EnableIrqs)point.disabled=false;
     }
    }
    successors[i].clear();
    if(b->successors.empty() && !exitIRQ)exitIRQ=point.disabled;
    auto edges=s.conditionEdges.find(b->id);bool bound=edges!=s.conditionEdges.end();
    if(bound) {
     std::vector<unsigned> expected=b->successors,actual;
     for(auto &edge:edges->second)actual.push_back(edge.successor);
     std::sort(expected.begin(),expected.end());std::sort(actual.begin(),actual.end());bound=expected==actual;
    }
    for(auto next:b->successors) {
     if(bound) {
      bool feasible=false;
      for(auto &edge:edges->second)if(edge.successor==next) {
       auto bits=scalarBits(edge.predicate,point.values,s.scalarTypes,point.disabled);
       auto truth=bits?scalarTruth(bits->bits):std::nullopt;
       feasible |= !truth || *truth==edge.truth;
      }
      if(!feasible)continue;
     }
     Point reached{next,point.disabled,point.values};auto identity=key(reached);
     auto [found,fresh]=ids.emplace(std::move(identity),ordered.size());
     unsigned successor=found->second;
     bool changed=fresh;
     if(fresh) {
      ordered.push_back(std::move(reached));successors.emplace_back();queued.push_back(false);
     } else {
      // Join only facts known on every incoming path at this source/IRQ
      // point. Losing bits requeues its transfer; counters never enumerate
      // every concrete value, and no iteration/depth bound truncates a loop.
      auto &known=ordered[successor].values;
      for(auto fact=known.begin();fact!=known.end();) {
       auto incoming=reached.values.find(fact->first);
       if(incoming==reached.values.end()){fact=known.erase(fact);changed=true;continue;}
       auto zero=fact->second.Zero & incoming->second.Zero;
       auto one=fact->second.One & incoming->second.One;
       changed |= zero!=fact->second.Zero || one!=fact->second.One;
       if(zero.isZero() && one.isZero())fact=known.erase(fact);
       else {fact->second.Zero=std::move(zero);fact->second.One=std::move(one);++fact;}
      }
     }
     if(changed && !queued[successor]){pending.push_back(successor);queued[successor]=true;}
     successors[i].push_back(successor);
    }
   }
   // Differing return IRQ states remain in the graph. The common checker
   // rejects a return that disagrees with this declared result.
   bool returnedIRQ=exitIRQ.value_or(bool(irq));
   std::set<std::string> exit=s.flow.required;
   for(auto &t:s.flow.released)exit.erase(t);
   exit.insert(s.flow.acquired.begin(),s.flow.acquired.end());
   for(size_t i=0;i<ordered.size();i++) {
    auto id=ordered[i].block;auto disabled=ordered[i].disabled;auto *b=graph.at(id);
    J::Array steps,successorIds;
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
    for(auto next:successors[i])successorIds.push_back(next);
    blocks.push_back(J::Object{{"before",state(s.flow.before.at(b->id),disabled)},{"steps",std::move(steps)},{"successors",std::move(successorIds)}});
   }
   auto before=state(s.flow.required,bool(irq)),returned=state(exit,returnedIRQ);
   // Hardware/source bindings do not confer inferred lock ownership. A
   // nonempty inferred entry requirement must be discharged by a caller;
   // it cannot be assumed at a source root by copying the callee state.
   result.push_back(J::Object{{"resources",std::move(declarations)},
    {"functions",J::Array{J::Object{{"name",name},{"before",J::Object(before)},{"after",J::Object(returned)},{"blocks",std::move(blocks)}}}},
    {"entries",J::Array{J::Object{{"function",0},{"before",rootStates&(1U<<context)?state({},bool(irq)):state(s.flow.required,bool(irq))},
      {"after",rootStates&(1U<<context)?state({},returnedIRQ):state(exit,returnedIRQ)}}}}});
  }
 }
 return result;
}
} // namespace ebpfos::contexts
