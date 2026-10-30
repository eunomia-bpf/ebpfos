// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Retain source operations before inlining, including operations compiled out
// by a Linux configuration. This produces facts; it admits no executable code.
#include <clang/AST/RecursiveASTVisitor.h>
#include <clang/Analysis/CFG.h>
#include <clang/Analysis/Analyses/Dominators.h>
#include <clang/AST/RecordLayout.h>
#include <clang/Basic/SourceManager.h>
#include <llvm/Support/JSON.h>
#include <llvm/ADT/ArrayRef.h>
#include <set>
#include <map>
namespace ebpfos::contexts {
using namespace clang;
namespace J = llvm::json;
inline std::string symbol(const FunctionDecl *f) {
 if(auto *label=f->getAttr<AsmLabelAttr>())return label->getLabel().str();
 return f->getNameAsString();
}
inline std::string location(ASTContext &c,SourceLocation loc) {
 auto &sm=c.getSourceManager();loc=sm.getExpansionLoc(loc);
 return sm.getFilename(loc).str()+":"+std::to_string(sm.getSpellingLineNumber(loc));
}
inline J::Object type(ASTContext &c,QualType t) {
 J::Object out{{"c_type",t.getCanonicalType().getAsString()},
  {"pointer",t->isPointerType()},{"integer",t->isIntegerType()},{"signed",t->isSignedIntegerType()}};
 QualType value=t;while(value->isPointerType())value=value->getPointeeType();
 if(t->isPointerType()) {
  auto pointee=t->getPointeeType();
  if(!pointee->isIncompleteType() && !pointee->isFunctionType() && !pointee->isVoidType() && !pointee->isVariablyModifiedType())
   out["pointee_bits"]=int64_t(c.getTypeSize(pointee));
 }
 if(auto *record=value->getAsRecordDecl()) {
  out["record"]=record->getQualifiedNameAsString();
  out["record_source"]=location(c,record->getLocation());
 }
 if(!t->isIncompleteType() && !t->isFunctionType() && !t->isVoidType() && !t->isVariablyModifiedType() && !t->isDependentType() && !t->isPlaceholderType())
  out["bits"]=int64_t(c.getTypeSize(t));
 return out;
}
inline J::Object value(ASTContext &c,const Expr *expression,const FunctionDecl *owner) {
 const Expr *e=expression->IgnoreParenImpCasts();
 J::Object out{{"type",type(c,e->getType())}};
 Expr::EvalResult evaluated;
 if(e->getType()->isIntegerType() && e->EvaluateAsInt(evaluated,c)) {
  llvm::SmallString<40> text;evaluated.Val.getInt().toString(text,10);
  out["constant"]=text.str().str();
 }
 if(auto *ref=dyn_cast<DeclRefExpr>(e)) {
  if(auto *parameter=dyn_cast<ParmVarDecl>(ref->getDecl())) {
   unsigned i=0;if(owner)for(auto *p:owner->parameters()){if(p==parameter)break;++i;}
   out["root"]="argument";out["index"]=i;
  } else if(auto *f=dyn_cast<FunctionDecl>(ref->getDecl())) {
   out["root"]="function";out["name"]=symbol(f);
  } else if(auto *v=dyn_cast<VarDecl>(ref->getDecl())) {
   out["root"]=v->hasGlobalStorage()?"global":"local";out["name"]=v->getNameAsString();
   out["source"]=location(c,v->getLocation());out["internal"]=v->getStorageClass()==SC_Static;
  } else out["root"]="constant";
 } else if(auto *member=dyn_cast<MemberExpr>(e)) {
  out["root"]="member";out["base"]=value(c,member->getBase(),owner);
  out["field"]=member->getMemberDecl()->getNameAsString();out["arrow"]=member->isArrow();
  if(auto *f=dyn_cast<FieldDecl>(member->getMemberDecl())) {
   out["record"]=f->getParent()->getQualifiedNameAsString();
   out["offset_bits"]=int64_t(c.getFieldOffset(f));
  }
 } else if(auto *u=dyn_cast<UnaryOperator>(e)) {
  out["root"]="unary";out["operation"]=UnaryOperator::getOpcodeStr(u->getOpcode()).str();
  out["operand"]=value(c,u->getSubExpr(),owner);
 } else if(auto *a=dyn_cast<ArraySubscriptExpr>(e)) {
  out["root"]="element";out["base"]=value(c,a->getBase(),owner);out["index_value"]=value(c,a->getIdx(),owner);
 } else if(auto *call=dyn_cast<CallExpr>(e)) {
  out["root"]="call_result";out["site"]=location(c,call->getExprLoc());
  out["offset"]=int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(call->getExprLoc())));
 } else if(auto *b=dyn_cast<BinaryOperator>(e)) {
  out["root"]="binary";out["operation"]=b->getOpcodeStr().str();
  out["left"]=value(c,b->getLHS(),owner);out["right"]=value(c,b->getRHS(),owner);
 } else if(auto *init=dyn_cast<InitListExpr>(e)) {
  out["root"]="aggregate";J::Array elements;
  for(auto *element:init->inits())elements.push_back(value(c,element,owner));
  out["elements"]=std::move(elements);
  if(init->hasArrayFiller())out["filler"]=value(c,init->getArrayFiller(),owner);
 } else if(isa<ImplicitValueInitExpr>(e)) {
  out["root"]="zero_initializer";
 } else if(auto *cast=dyn_cast<ExplicitCastExpr>(e)) {
  out["root"]="cast";out["operand"]=value(c,cast->getSubExpr(),owner);
 } else {out["root"]="unknown";out["expression"]=e->getStmtClassName();}
 return out;
}
// One walk over declarations and statements is enough for this C producer.
// Keep this separate from the compiler's generic RecursiveASTVisitor: each
// additional visitor instantiates the complete Clang C++ traversal machinery.
class SourceWalk {
 std::set<const Decl *> declarations;
 std::set<const Stmt *> statements;
protected:
 virtual void visitDecl(Decl *) {}
 virtual bool visitStmt(Stmt *) {return true;}
public:
 virtual ~SourceWalk()=default;
 void TraverseDecl(Decl *d) {
  if(!d || !declarations.insert(d).second)return;
  visitDecl(d);
  if(auto *v=dyn_cast<VarDecl>(d);v && v->hasInit())TraverseStmt(v->getInit());
  if(auto *f=dyn_cast<FunctionDecl>(d);f && f->doesThisDeclarationHaveABody())TraverseStmt(f->getBody());
  if(auto *dc=dyn_cast<DeclContext>(d))for(auto *child:dc->decls())TraverseDecl(child);
 }
 void TraverseStmt(Stmt *s) {
  if(!s || !statements.insert(s).second || !visitStmt(s))return;
  if(auto *decl=dyn_cast<DeclStmt>(s))for(auto *d:decl->decls())TraverseDecl(d);
  for(auto *child:s->children())TraverseStmt(child);
 }
};
class Types : public SourceWalk {
 void visitDecl(Decl *d) override {
  if(auto *r=dyn_cast<RecordDecl>(d))VisitRecordDecl(r);
  if(auto *v=dyn_cast<VarDecl>(d))VisitVarDecl(v);
 }
 ASTContext &context;
 std::set<const TagDecl *> seen;
public:
 J::Array records,globals;
 explicit Types(ASTContext &c):context(c){}
 bool VisitRecordDecl(RecordDecl *r) {
  if(!r->isCompleteDefinition() || !seen.insert(r->getCanonicalDecl()).second)return true;
  J::Array fields;unsigned index=0;
  for(auto *f:r->fields()) {
   auto t=type(context,f->getType());
   fields.push_back(J::Object{{"name",f->getNameAsString()}, {"index",index++},
    {"offset_bits",int64_t(context.getFieldOffset(f))},{"type",std::move(t)},
    {"bitfield",f->isBitField()},{"width_bits",int64_t(f->isBitField()?f->getBitWidthValue(context):(f->getType()->isIncompleteType() || f->getType()->isVariablyModifiedType()?0:context.getTypeSize(f->getType())))}});
  }
  records.push_back(J::Object{{"name",r->getQualifiedNameAsString()},
   {"source",location(context,r->getLocation())},{"union",r->isUnion()},
   {"bits",int64_t(context.getASTRecordLayout(r).getSize().getQuantity())*8},
   {"fields",std::move(fields)}});
  return true;
 }
 bool VisitVarDecl(VarDecl *v) {
  if(!v->hasGlobalStorage() || v->isThisDeclarationADefinition(context)==VarDecl::DeclarationOnly)return true;
  J::Object row{{"name",v->getNameAsString()},{"source",location(context,v->getLocation())},
   {"internal",v->getStorageClass()==SC_Static},{"type",type(context,v->getType())}};
  if(auto *section=v->getAttr<SectionAttr>())row["section"]=section->getName().str();
  if(v->hasInit())row["initializer"]=value(context,v->getInit(),nullptr);
  else row["zero_initialized"]=true;
  globals.push_back(std::move(row));return true;
 }
};

class Entries : public SourceWalk {
 void visitDecl(Decl *d) override {if(auto *v=dyn_cast<VarDecl>(d))VisitVarDecl(v);}
 bool visitStmt(Stmt *s) override {
  if(auto *call=dyn_cast<CallExpr>(s))VisitCallExpr(call);
  if(auto *init=dyn_cast<InitListExpr>(s))VisitInitListExpr(init);
  return true;
 }
 ASTContext &context;
 std::map<const FunctionDecl *,std::map<std::string,std::set<std::string>>> entries;
 std::map<std::string,uint64_t> constants;
 void record(const Expr *e,llvm::StringRef kind,llvm::StringRef reason) {
  struct Targets : SourceWalk {
   bool visitStmt(Stmt *s) override {
    if(auto *ref=dyn_cast<DeclRefExpr>(s))VisitDeclRefExpr(ref);
    return !isa<CallExpr>(s);
   }
   Entries &owner;std::string kind,reason;
   Targets(Entries &o,llvm::StringRef k,llvm::StringRef r):owner(o),kind(k.str()),reason(r.str()){}
   bool VisitDeclRefExpr(DeclRefExpr *ref) {
    if(auto *f=dyn_cast<FunctionDecl>(ref->getDecl()))owner.entries[f->getCanonicalDecl()][kind].insert(reason);
    return true;
   }
  } targets(*this,kind,reason);
  targets.TraverseStmt(const_cast<Expr *>(e));
 }
public:
 explicit Entries(ASTContext &c):context(c){}
 void collect(TranslationUnitDecl *unit) {
  struct Constants : SourceWalk {
   void visitDecl(Decl *d) override {if(auto *c=dyn_cast<EnumConstantDecl>(d))VisitEnumConstantDecl(c);}
   Entries &owner;Constants(Entries &o):owner(o){}
   bool VisitEnumConstantDecl(EnumConstantDecl *c) {
    if(c->getInitVal().getActiveBits()<=64)owner.constants[c->getNameAsString()]=c->getInitVal().getZExtValue();
    return true;
   }
  } constants(*this);constants.TraverseDecl(unit);TraverseDecl(unit);
 }
 bool VisitCallExpr(CallExpr *call) {
  auto *f=call->getDirectCallee();if(!f)return true;
  auto name=f->getName();unsigned argument=1;llvm::StringRef kind;
  if(name=="request_any_context_irq") {
   if(call->getNumArgs()>1){record(call->getArg(1),"hardirq",name);record(call->getArg(1),"task",name);}return true;
  }
  if(name=="timer_init_key" || name=="timer_setup" || name=="tasklet_setup" || name=="tasklet_init" || name=="open_softirq")kind="softirq";
  else if(name=="request_irq" || name=="request_percpu_irq" || name=="request_nmi" || name=="request_percpu_nmi")kind=name.contains("nmi")?"nmi":"hardirq";
  else if(name=="request_threaded_irq") {
   if(call->getNumArgs()>1)record(call->getArg(1),"hardirq",name);
   if(call->getNumArgs()>2)record(call->getArg(2),"task",name);
   return true;
  } else if(name=="hrtimer_setup" && call->getNumArgs()>3) {
   Expr::EvalResult mode;auto hard=constants.find("HRTIMER_MODE_HARD");
   if(hard!=constants.end() && call->getArg(3)->EvaluateAsInt(mode,context) && mode.Val.getInt().getActiveBits()<=64)
    {
     auto bits=mode.Val.getInt().getZExtValue();auto soft=constants.find("HRTIMER_MODE_SOFT");
     if(bits&hard->second)kind="hardirq";
     else if(soft!=constants.end() && (bits&soft->second))kind="softirq";
     else {record(call->getArg(1),"hardirq",name);record(call->getArg(1),"softirq",name);return true;}
    }
   else {
    // Unknown mode is a union of possible contexts, never permission to sleep.
    record(call->getArg(1),"hardirq",name);record(call->getArg(1),"softirq",name);return true;
   }
  } else return true;
  if(call->getNumArgs()>argument)record(call->getArg(argument),kind,name);
  return true;
 }
 bool VisitInitListExpr(InitListExpr *init) {
  if(!init->isSemanticForm())return true;
  auto *recordType=init->getType()->getAs<RecordType>();if(!recordType)return true;
  auto *r=recordType->getDecl();unsigned index=0;
  for(auto *field:r->fields()) {
   if(index>=init->getNumInits())break;
   auto *e=init->getInit(index++);auto t=field->getType();
   if(!t->isFunctionPointerType())continue;
   if(r->getName()=="file_operations")record(e,"task","file_operations."+field->getNameAsString());
   else if(r->getName()=="irqaction" && field->getName()=="handler")record(e,"hardirq","irqaction.handler");
   else if(r->getName()=="irqaction" && field->getName()=="thread_fn")record(e,"task","irqaction.thread_fn");
  }
  return true;
 }
 bool VisitVarDecl(VarDecl *v) {
  if(!v->hasInit())return true;
  if(v->getName()=="sys_call_table" || v->getName()=="ia32_sys_call_table" || v->getName()=="x32_sys_call_table")
   record(v->getInit(),"task",v->getName());
  if(auto *section=v->getAttr<SectionAttr>();section && section->getName().starts_with(".initcall"))
   record(v->getInit(),"boot",section->getName());
  return true;
 }
 J::Array bindings() const {
  J::Array out;
  for(auto &[f,kinds]:entries)for(auto &[kind,reasons]:kinds) {
   J::Array why;for(auto &reason:reasons)why.push_back(reason);
   out.push_back(J::Object{{"function",symbol(f)},{"internal",f->getStorageClass()==SC_Static},
    {"kind",kind},{"source_bindings",std::move(why)}});
  }
  return out;
 }
 J::Array forFunction(FunctionDecl *f) const {
  J::Array out;auto found=entries.find(f->getCanonicalDecl());if(found==entries.end())return out;
  for(auto &[kind,reasons]:found->second) {
   J::Array why;for(auto &reason:reasons)why.push_back(reason);
   out.push_back(J::Object{{"kind",kind},{"source_bindings",std::move(why)}});
  }
  return out;
 }
};

inline J::Object assemblyEvent(ASTContext &c,const AsmStmt *assembly) {
 J::Object event;
 event["operation"]="assembly";
 // An empty operand-free compiler barrier emits no instruction and has
 // no execution-context transfer. Keep its ordering/clobber facts; an
 // output, input, branch or other clobber still needs its own contract.
 if(auto *gnu=dyn_cast<GCCAsmStmt>(assembly)) {
  J::Array clobbers;
  bool preserved=gnu->getAsmString()->getString().trim().empty() &&
   !gnu->getNumInputs() && !gnu->getNumOutputs() && !gnu->isAsmGoto();
  for(unsigned i=0;i<gnu->getNumClobbers();i++) {
   auto clobber=gnu->getClobber(i);clobbers.push_back(clobber.str());
   preserved &= clobber=="memory" || clobber=="cc";
  }
  event["template"]=gnu->getAsmString()->getString().str();
  event["clobbers"]=std::move(clobbers);event["context_preserved"]=preserved;
 }
 event["source"]=location(c,assembly->getBeginLoc());
 event["offset"]=int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(assembly->getBeginLoc())));
 return event;
}

struct SourceContextMarker { SourceLocation location; std::string effect; };

inline J::Object cfg(FunctionDecl *f,llvm::ArrayRef<SourceContextMarker> markers={}) {
 auto &c=f->getASTContext();CFG::BuildOptions options;options.setAllAlwaysAdd();options.AddImplicitDtors=true;
 auto graph=CFG::buildCFG(f,f->getBody(),&c,options);
 if(!graph)return J::Object{{"complete",false},{"reason","source CFG unavailable"}};
 J::Array blocks,parameters;std::set<size_t> boundMarkers;
 std::map<size_t,const CFGBlock *> markerBlocks;
 auto matches=[&](SourceLocation point,SourceLocation marker) {
  if(point.isInvalid() || marker.isInvalid())return false;
  // A call inside an enclosing macro keeps its exact token position. Using
  // the outermost expansion would move it before earlier lock operations.
  return marker.isMacroID()?point==marker:c.getSourceManager().getExpansionLoc(point)==marker;
 };
 if(!markers.empty()) {
  CFGDomTree dominance(graph.get());
  for(size_t i=0;i<markers.size();i++) {
   std::set<const CFGBlock *> candidates;
   auto marker=markers[i].location;
   if(marker.isInvalid())continue;
   for(auto *block:*graph)for(auto &element:*block)if(auto statement=element.getAs<CFGStmt>())
    if(matches(statement->getStmt()->getBeginLoc(),marker) &&
       dominance.getBase().isReachableFromEntry(block))candidates.insert(block);
   // A macro may expand into several blocks. Its obligation belongs at
   // the first matching point which dominates that entire expansion.
   for(auto *candidate:candidates) {
    bool first=true;
    for(auto *other:candidates)first &= dominance.dominates(candidate,other);
    if(first){markerBlocks.emplace(i,candidate);break;}
   }
  }
 }
 for(auto *p:f->parameters())parameters.push_back(type(c,p->getType()));
 for(auto *block:*graph) {
  J::Array events,successors;bool containsTerminator=false;
  for(auto edge:block->succs())if(auto *next=edge.getReachableBlock())successors.push_back(next->getBlockID());
  for(auto &element:*block) {
   auto statement=element.getAs<CFGStmt>();
   if(!statement) {
    if(element.getKind()==CFGElement::CleanupFunction || element.getAs<CFGImplicitDtor>())
     events.push_back(J::Object{{"operation","implicit_cleanup"}});
    continue;
   }
   auto *s=statement->getStmt();J::Object event;
   containsTerminator |= s==block->getTerminatorStmt();
   auto &sm=c.getSourceManager();auto point=s->getBeginLoc();
   // Even a diagnostic compiled to an empty statement has a source CFG
   // location. Keep its obligation here, after prior resource operations.
   for(size_t i=0;i<markers.size();i++)if(!boundMarkers.count(i)) {
    auto marker=markers[i].location;
    if(!matches(point,marker) ||
       !markerBlocks.count(i) || markerBlocks.at(i)!=block)continue;
    events.push_back(J::Object{{"operation","context"},{"effect",markers[i].effect},
     {"source",location(c,marker)},{"offset",int64_t(sm.getFileOffset(sm.getExpansionLoc(marker)))}});
    boundMarkers.insert(i);
   }
   if(auto *call=dyn_cast<CallExpr>(s)) {
    event["operation"]="call";event["callee"]=call->getDirectCallee()?symbol(call->getDirectCallee()):"";
    event["callee_internal"]=call->getDirectCallee() && call->getDirectCallee()->getStorageClass()==SC_Static;
    event["target"]=value(c,call->getCallee(),f);J::Array args;
    for(auto *a:call->arguments())args.push_back(value(c,a,f));event["arguments"]=std::move(args);
    event["result"]=value(c,call,f);
   } else if(auto *b=dyn_cast<BinaryOperator>(s);b && b->isAssignmentOp()) {
    event["operation"]="store";event["address"]=value(c,b->getLHS(),f);
    event["value"]=value(c,b->getRHS(),f);event["assignment"]=b->getOpcodeStr().str();
   } else if(auto *decl=dyn_cast<DeclStmt>(s)) {
    for(auto *d:decl->decls())if(auto *v=dyn_cast<VarDecl>(d);v && v->hasInit())
     events.push_back(J::Object{{"operation","initialize"},{"name",v->getNameAsString()},
      {"source",location(c,v->getLocation())},{"type",type(c,v->getType())},{"value",value(c,v->getInit(),f)}});
    continue;
   } else if(auto *cast=dyn_cast<ImplicitCastExpr>(s);cast && cast->getCastKind()==CK_LValueToRValue) {
    event["operation"]="load";event["address"]=value(c,cast->getSubExpr(),f);
   } else if(auto *u=dyn_cast<UnaryOperator>(s);u && u->isIncrementDecrementOp()) {
    event["operation"]="store";event["address"]=value(c,u->getSubExpr(),f);event["assignment"]=UnaryOperator::getOpcodeStr(u->getOpcode()).str();
   } else if(auto *assembly=dyn_cast<AsmStmt>(s)) {event=assemblyEvent(c,assembly);}
   else if(auto *ret=dyn_cast<ReturnStmt>(s)) {
    event["operation"]="return";if(ret->getRetValue())event["value"]=value(c,ret->getRetValue(),f);
   } else continue;
   event["source"]=location(c,s->getBeginLoc());
   event["offset"]=int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(s->getBeginLoc())));
   events.push_back(std::move(event));
  }
  // Clang places asm goto in the terminator, not in the CFG elements.
  // It needs the same effect obligation as assembly in an ordinary block.
  if(auto *assembly=dyn_cast_or_null<AsmStmt>(block->getTerminatorStmt());assembly && !containsTerminator)
   events.push_back(assemblyEvent(c,assembly));
  J::Object row{{"id",block->getBlockID()},{"events",std::move(events)},{"successors",std::move(successors)}};
  if(auto *condition=dyn_cast_or_null<Expr>(block->getTerminatorCondition()))row["condition"]=value(c,condition,f);
  if(auto *terminator=block->getTerminatorStmt())row["terminator"]=terminator->getStmtClassName();
  if(auto *label=dyn_cast_or_null<CaseStmt>(block->getLabel()))row["case_value"]=value(c,label->getLHS(),f);
  else if(isa_and_nonnull<DefaultStmt>(block->getLabel()))row["default_case"]=true;
  blocks.push_back(std::move(row));
 }
 return J::Object{{"complete",true},{"entry",graph->getEntry().getBlockID()},{"exit",graph->getExit().getBlockID()},
  {"parameters",std::move(parameters)},{"context_markers_complete",boundMarkers.size()==markers.size()},
  {"blocks",std::move(blocks)}};
}
} // namespace ebpfos::contexts
