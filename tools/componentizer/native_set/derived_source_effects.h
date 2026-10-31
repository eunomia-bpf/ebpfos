// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "derived_source_cfg.h"
#include "../effects/derived_resource_summary.h"
#include <clang/Lex/Lexer.h>
#include <llvm/ADT/StringExtras.h>
#include <llvm/ADT/SmallVector.h>
namespace ebpfos::contexts {
// Bind source contract expressions to declarations. BTF context tags contain
// C spelling rather than ASTs when WARN_CONTEXT_ANALYSIS is disabled. Accept
// the direct identifier form here; complex forms stay explicit, never grants.
inline J::Object taggedResource(ASTContext &c,const FunctionDecl *function,llvm::StringRef expression) {
 auto text=expression.trim();
 // Empty list elements and compound spellings must never bind an unnamed
 // parameter or an unrelated declaration through identifier-table lookup.
 if(text.empty() || !(llvm::isAlpha(text.front()) || text.front()=='_'))
  return J::Object{{"root","unknown"},{"expression",text.str()}};
 for(char ch:text)if(!(llvm::isAlnum(ch) || ch=='_'))return J::Object{{"root","unknown"},{"expression",text.str()}};
 const ValueDecl *declaration=nullptr;
 for(auto *p:function->parameters())if(p->getName()==text)declaration=p;
 if(!declaration) {
  auto name=DeclarationName(&c.Idents.get(text));
  auto lookup=function->getDeclContext()->lookup(name);
  for(auto *d:lookup)if(auto *v=dyn_cast<ValueDecl>(d)) {
   if(declaration && declaration!=v)return J::Object{{"root","unknown"},{"expression",text.str()}};
   declaration=v;
  }
 }
 if(!declaration)return J::Object{{"root","unknown"},{"expression",text.str()}};
 auto *reference=DeclRefExpr::Create(c,NestedNameSpecifierLoc(),SourceLocation(),const_cast<ValueDecl *>(declaration),false,
     declaration->getLocation(),declaration->getType(),VK_LValue);
 return value(c,reference,function);
}
inline J::Array declaredResources(const FunctionDecl *function) {
 auto &c=function->getASTContext();J::Array effects;
 auto add=[&](llvm::StringRef operation,bool shared,J::Object resource,llvm::StringRef origin) {
  effects.push_back(J::Object{{"operation",operation.str()},{"shared",shared},{"resource",std::move(resource)},
    {"origin",origin.str()},{"source",location(c,function->getLocation())}});
 };
 // Prefer semantic Clang attributes if present. BTF copies of those same
 // attributes must not turn one acquisition into two acquisitions.
 bool semantic=false;
 for(auto *attr:function->attrs()) {
  if(auto *a=dyn_cast<AcquireCapabilityAttr>(attr)) {semantic=true;for(auto *e:a->args())add("acquire",a->isShared(),value(c,e,function),"clang capability");}
  if(auto *a=dyn_cast<ReleaseCapabilityAttr>(attr)) {semantic=true;for(auto *e:a->args())add("release",a->isShared(),value(c,e,function),"clang capability");}
  if(auto *a=dyn_cast<RequiresCapabilityAttr>(attr)) {semantic=true;for(auto *e:a->args())add("require",a->isShared(),value(c,e,function),"clang capability");}
  // A source assumption needs its caller's capability; it cannot acquire it.
  if(auto *a=dyn_cast<AssertCapabilityAttr>(attr)) {semantic=true;for(auto *e:a->args())add("require",a->isShared(),value(c,e,function),"clang capability assertion");}
  if(auto *a=dyn_cast<LocksExcludedAttr>(attr)) {semantic=true;for(auto *e:a->args())add("exclude",false,value(c,e,function),"clang capability");}
  if(auto *a=dyn_cast<TryAcquireCapabilityAttr>(attr)) {
   semantic=true;
   for(auto *e:a->args())effects.push_back(J::Object{{"operation","try_acquire"},{"resource",value(c,e,function)},
    {"shared",a->isShared()},{"success",value(c,a->getSuccessValue(),function)},{"source",location(c,function->getLocation())}});
  }
 }
 if(!semantic)for(auto *attr:function->specific_attrs<BTFDeclTagAttr>()) {
  auto tag=attr->getBTFDeclTag();
  for(auto operation:{"acquire","acquire_shared","release","release_shared","require","require_shared","assert","assert_shared","exclude","try_acquire","try_acquire_shared"}) {
   std::string prefix="context_"+std::string(operation)+":";
   if(!tag.starts_with(prefix))continue;
   auto expression=tag.drop_front(prefix.size());
   llvm::StringRef normalized=operation;bool shared=normalized.consume_back("_shared");
   if(normalized=="assert")normalized="require";
   if(normalized=="try_acquire") {
    effects.push_back(J::Object{{"operation","unresolved"},{"shared",shared},{"reason","conditional context tag requires return-path binding"},{"annotation",tag.str()}});
   } else {
    // The annotation macros are variadic. Every atom contributes a duty;
    // keep empty/unsupported atoms unresolved rather than dropping them.
    llvm::SmallVector<llvm::StringRef,4> resources;
    expression.split(resources,',',-1,true);
    for(auto resource:resources)add(normalized,shared,
        taggedResource(c,function,resource),"source BTF context tag");
   }
  }
 }
 return effects;
}
inline J::Object resourceCFG(FunctionDecl *function,llvm::ArrayRef<SourceContextMarker> markers={}) {
 auto graph=cfg(function,markers);auto &c=function->getASTContext();
 struct Calls : SourceWalk {
  ASTContext &context;const FunctionDecl *owner;
  std::map<std::string,J::Array> contracts;
  std::set<std::string> ambiguous;
  Calls(ASTContext &c,const FunctionDecl *f):context(c),owner(f){}
  static std::string key(const J::Object &event) {
   std::string encoded;llvm::raw_string_ostream out(encoded);
   out<<event.getString("callee").value_or("")<<':'<<J::Value(*event.get("result"))<<':'<<J::Value(*event.get("arguments"));return encoded;
  }
  void record(const J::Object &descriptor,const FunctionDecl *callee) {
   auto effects=declaredResources(callee);auto &args=*descriptor.getArray("arguments");
   for(auto &v:effects)if(auto *e=v.getAsObject())if(auto *resource=e->get("resource"))(*e)["resource"]=bindResource(*resource,args);
   auto id=key(descriptor);auto found=contracts.find(id);
   if(found!=contracts.end() && J::Value(J::Array(found->second))!=J::Value(J::Array(effects)))ambiguous.insert(id);
   else contracts[id]=std::move(effects);
  }
  void visitDecl(Decl *d)override {
   if(auto *v=dyn_cast<VarDecl>(d))if(auto *cleanup=v->getAttr<CleanupAttr>())
    record(cleanupCall(context,v,owner),cleanup->getFunctionDecl());
  }
  bool visitStmt(Stmt *s)override {
   auto *call=dyn_cast<CallExpr>(s);if(!call || !call->getDirectCallee())return true;
   if(integerPredictionValue(call))return true;
   J::Array args;for(auto *a:call->arguments())args.push_back(value(context,a,owner));
   record(callEvent(call->getDirectCallee(),value(context,call->getCallee(),owner),std::move(args),value(context,call,owner)),call->getDirectCallee());
   return true;
  }
 } calls(c,function);
 calls.TraverseStmt(function->getBody());
 if(auto *blocks=graph.getArray("blocks"))for(auto &block:*blocks)if(auto *events=block.getAsObject()->getArray("events"))for(auto &v:*events) {
  auto &event=*v.getAsObject();if(event.getString("operation")!="call")continue;
  auto key=Calls::key(event);auto found=calls.contracts.find(key);
  if(calls.ambiguous.count(key))event["resource_effects"]=J::Array{J::Object{{"operation","unresolved"},{"reason","ambiguous source call binding"}}};
  else if(found!=calls.contracts.end())event["resource_effects"]=J::Array(found->second);
 }
 graph["declared_resources"]=declaredResources(function);
 return graph;
}
} // namespace ebpfos::contexts
