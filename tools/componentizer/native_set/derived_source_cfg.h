// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Retain source operations before inlining, including operations compiled out
// by a Linux configuration. This produces facts; it admits no executable code.
#include <clang/AST/RecursiveASTVisitor.h>
#include <clang/Analysis/CFG.h>
#include <clang/Analysis/Analyses/Dominators.h>
#include <clang/AST/RecordLayout.h>
#include <clang/AST/ParentMapContext.h>
#include <optional>
#include <clang/Basic/SourceManager.h>
#include <clang/Basic/TargetInfo.h>
#include "../plan/asm_lifter.h"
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
  {"unqualified",t.getCanonicalType().getUnqualifiedType().getAsString()},{"address_space",int64_t(t.getAddressSpace())},
  {"pointer",t->isPointerType()},{"integer",t->isIntegerType()},{"signed",t->isSignedIntegerType()},{"boolean",t->isBooleanType()},{"volatile",t.isVolatileQualified()},{"const",t.isConstQualified()}};
 if(t->isIntegerType())out["value_bits"]=int64_t(c.getIntWidth(t));
 QualType value=t;unsigned depth=0;while(value->isPointerType()){++depth;value=value->getPointeeType();}
 out["pointer_depth"]=depth;
 if(t->isPointerType()) {
  auto pointee=t->getPointeeType();
  if(pointee->isIntegerType())out["scalar_pointee"]=type(c,pointee);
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
 // Preserve integer conversions chosen by Clang. Their precision and
 // signedness, including _BitInt and Boolean conversion, affect predicates.
 if(auto *cast=dyn_cast<ImplicitCastExpr>(expression->IgnoreParens()))
  if(cast->getType()->isIntegerType() && cast->getSubExpr()->getType()->isIntegerType()) {
   if(cast->getCastKind()==CK_LValueToRValue)
    return J::Object{{"root","scalar_read"},{"type",type(c,cast->getType())},
     {"expression_id",int64_t(cast->getExprLoc().getRawEncoding())},{"address",value(c,cast->getSubExpr(),owner)}};
   return J::Object{{"root","cast"},{"type",type(c,cast->getType())},{"operand",value(c,cast->getSubExpr(),owner)}};
  }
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
   if(v->hasLocalStorage())out["declaration_id"]=int64_t(v->getLocation().getRawEncoding());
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
  out["root"]="call_result";out["expression_id"]=int64_t(call->getExprLoc().getRawEncoding());out["site"]=location(c,call->getExprLoc());
  out["offset"]=int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(call->getExprLoc())));
 } else if(auto *b=dyn_cast<BinaryOperator>(e)) {
  out["root"]=b->isAssignmentOp() && b->getType()->isIntegerType()?"scalar_update":"binary";
  if(b->isAssignmentOp())out["expression_id"]=int64_t(b->getExprLoc().getRawEncoding());
  out["operation"]=b->getOpcodeStr().str();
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
// Explicit and implicit C calls use one event shape. Cleanup attributes
// already execute in compiled C; only their Clang CFG occurrence is recorded.
inline J::Object callEvent(const FunctionDecl *callee,J::Value target,J::Array arguments,J::Value result) {
 return J::Object{{"operation","call"},{"callee",callee?symbol(callee):""},
  {"callee_internal",callee && callee->getStorageClass()==SC_Static},
  {"target",std::move(target)},{"arguments",std::move(arguments)},{"result",std::move(result)}};
}
inline J::Object cleanupCall(ASTContext &c,const VarDecl *variable,const FunctionDecl *owner) {
 auto *callee=variable->getAttr<CleanupAttr>()->getFunctionDecl();
 auto *reference=DeclRefExpr::Create(c,NestedNameSpecifierLoc(),SourceLocation(),const_cast<VarDecl *>(variable),false,
  variable->getLocation(),variable->getType(),VK_LValue);
 J::Array args;args.push_back(J::Object{{"root","unary"},{"operation","&"},
  {"type",type(c,c.getPointerType(variable->getType()))},{"operand",value(c,reference,owner)}});
 auto where=variable->getLocation();
 auto event=callEvent(callee,J::Object{{"root","function"},{"name",symbol(callee)},{"type",type(c,callee->getType())}},
  std::move(args),J::Object{{"root","call_result"},{"type",type(c,callee->getReturnType())},
   {"expression_id",int64_t(where.getRawEncoding())}});
 event["implicit_cleanup"]=true;
 // The declaration anchors display metadata; execution order comes from the
 // actual CFGCleanupFunction element, including every scope-exit edge.
 event["source"]=location(c,where);
 event["offset"]=int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(where)));
 return event;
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
// Bind a macro argument through the typed AST that actually consumed it.
// Spelling endpoints distinguish expressions inside an enclosing expansion;
// ambiguous or absent AST evidence remains an unresolved resource.
inline J::Value sourceArgument(FunctionDecl *owner,SourceRange range) {
 struct Argument : SourceWalk {
  FunctionDecl *owner;ASTContext &context;SourceRange range;
  std::optional<J::Value> expression;bool ambiguous=false;
  Argument(FunctionDecl *f,SourceRange r):owner(f),context(f->getASTContext()),range(r){}
  bool visitStmt(Stmt *s)override {
   auto *e=dyn_cast<Expr>(s);if(!e)return true;auto &sm=context.getSourceManager();
   if(sm.getSpellingLoc(e->getBeginLoc())!=sm.getSpellingLoc(range.getBegin()) ||
      sm.getSpellingLoc(e->getEndLoc())!=sm.getSpellingLoc(range.getEnd()))return true;
   J::Value here(value(context,e,owner));
   if(expression && *expression!=here)ambiguous=true;
   else expression=std::move(here);
   return true;
  }
 } argument(owner,range);
 if(range.isValid())argument.TraverseStmt(owner->getBody());
 if(!argument.ambiguous && argument.expression)return std::move(*argument.expression);
 return J::Object{{"root","unknown"},{"reason","source assertion argument unavailable or ambiguous"}};
}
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

inline J::Array assemblyEvents(ASTContext &c,const AsmStmt *assembly,const FunctionDecl *owner) {
 J::Array events;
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
  // Use the lowering pass's MC decoder, not assembly spelling. Source
  // operands, branches or nonstandard clobbers remain explicit obligations.
  bool irqShape=gnu->isVolatile() && !gnu->getNumInputs() && !gnu->getNumOutputs() &&
    !gnu->isAsmGoto() && c.getTargetInfo().getTriple().isX86();
  for(unsigned i=0;i<gnu->getNumClobbers();i++)
   irqShape &= gnu->getClobber(i)=="memory" || gnu->getClobber(i)=="cc";
  if(irqShape)if(auto state=asm_lifter::irqState(gnu->generateAsmString(c)))
   event["irq_effect"]=*state?"disable_irq":"enable_irq";
  bool snapshot=gnu->isVolatile() && !gnu->getNumInputs() && gnu->getNumOutputs()==1 &&
   !gnu->isAsmGoto() && c.getTargetInfo().getTriple().getArch()==llvm::Triple::x86_64;
  for(unsigned i=0;i<gnu->getNumClobbers();i++)
   snapshot &= gnu->getClobber(i)=="memory" || gnu->getClobber(i)=="cc";
  if(snapshot) {
   auto constraint=gnu->getOutputConstraint(0);auto t=gnu->getOutputExpr(0)->getType();
   snapshot=(constraint=="=r" || constraint=="=q" || constraint=="=er") &&
     t->isIntegerType() && c.getTypeSize(t)==64 && asm_lifter::flagsSnapshot(gnu->generateAsmString(c));
  }
  // Snapshotting RFLAGS does not disable IRQs or acquire a saved-state token.
  // Its output is still a real source write, recorded below for F7.
  if(snapshot) {preserved=true;event["irq_effect"]="read_flags";}
  event["template"]=gnu->getAsmString()->getString().str();
  event["clobbers"]=std::move(clobbers);event["context_preserved"]=preserved;
 }
 event["source"]=location(c,assembly->getBeginLoc());
 event["offset"]=int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(assembly->getBeginLoc())));
 // GNU output operands are lvalue writes even when the CFG has no ordinary
 // assignment for them. Keep read/write operands' input use as well.
 if(auto *gnu=dyn_cast<GCCAsmStmt>(assembly))for(unsigned i=0;i<gnu->getNumOutputs();i++)
  if(gnu->getOutputConstraint(i).starts_with("+"))
   events.push_back(J::Object{{"operation","load"},{"address",value(c,gnu->getOutputExpr(i),owner)},
    {"source",location(c,assembly->getBeginLoc())},{"offset",*event.getInteger("offset")}});
 bool flagsRead=event.getString("irq_effect")=="read_flags";
 events.push_back(std::move(event));
 if(auto *gnu=dyn_cast<GCCAsmStmt>(assembly))for(unsigned i=0;i<gnu->getNumOutputs();i++)
  events.push_back(J::Object{{"operation","store"},{"address",value(c,gnu->getOutputExpr(i),owner)},
   {"value",J::Object{{"root",flagsRead?"irq_flags":"unknown"},{"reason","source assembly output"},{"type",type(c,gnu->getOutputExpr(i)->getType())}}},
   {"assignment","="},{"source",location(c,assembly->getBeginLoc())},
   {"offset",int64_t(c.getSourceManager().getFileOffset(c.getSourceManager().getExpansionLoc(assembly->getBeginLoc())))}});
 return events;
}

// Local pointer substitution requires stable bits and a dominating initializer.
// Reads of the pointee are separate from writes/escapes of the pointer slot.
class PointerValues : public SourceWalk {
 struct Point {const CFGBlock *block;unsigned index;};
 ASTContext &context;const FunctionDecl *owner;CFGDomTree &dominance;
 std::map<const Stmt *,Point> points;
 std::set<const Stmt *> ambiguous;
 std::map<const VarDecl *,Point> initializers;
 std::set<const VarDecl *> repeated,unsafe,scalars,scalarUnsafe,scalarAddresses;
 void visitDecl(Decl *d)override {
  if(auto *v=dyn_cast<VarDecl>(d);v && v->getDeclContext()==owner && v->getType()->isIntegerType()) {
   scalars.insert(v);
   if(v->hasAttr<CleanupAttr>())scalarAddresses.insert(v);
  }
 }
 std::map<const VarDecl *,std::vector<const DeclRefExpr *>> reads;
 std::optional<Point> point(const Stmt *node) {
  while(node) {
   if(ambiguous.count(node))return {};
   if(auto found=points.find(node);found!=points.end())return found->second;
   auto parents=context.getParents(*node);if(parents.size()!=1)return {};
   node=parents[0].get<Stmt>();
  }
  return {};
 }
 bool visitStmt(Stmt *s)override {
  auto *ref=dyn_cast<DeclRefExpr>(s);auto *v=ref?dyn_cast<VarDecl>(ref->getDecl()):nullptr;
  if(!v || v->getDeclContext()!=owner)return true;
  if(v->getType()->isIntegerType()) {
   scalars.insert(v);const Stmt *node=ref;bool safe=false;
   while(node) {
    auto parents=context.getParents(*node);if(parents.size()!=1)break;
    auto *parent=parents[0].get<Stmt>();
    if(isa_and_nonnull<ParenExpr>(parent)){node=parent;continue;}
    if(auto *cast=dyn_cast_or_null<ImplicitCastExpr>(parent))safe=cast->getCastKind()==CK_LValueToRValue;
    if(auto *b=dyn_cast_or_null<BinaryOperator>(parent))safe=b->isAssignmentOp() && b->getLHS()==node;
    if(auto *u=dyn_cast_or_null<UnaryOperator>(parent)) {
     safe=u->isIncrementDecrementOp();
     if(u->getOpcode()==UO_AddrOf){scalarAddresses.insert(v);safe=true;}
    }
    if(isa_and_nonnull<GCCAsmStmt>(parent))safe=true; // explicit output stores are retained
    if(auto *trait=dyn_cast_or_null<UnaryExprOrTypeTraitExpr>(parent))safe=!trait->getTypeOfArgument()->isVariablyModifiedType();
    break;
   }
   if(!safe)scalarUnsafe.insert(v);
   return true;
  }
  if(!v->getType()->isPointerType())return true;
  // Non-VLA sizeof/alignof does not read, write or expose the pointer slot.
  const Stmt *node=ref;
  while(node) {
   if(auto *trait=dyn_cast<UnaryExprOrTypeTraitExpr>(node))
    if(!trait->getTypeOfArgument()->isVariablyModifiedType())return true;
   auto parents=context.getParents(*node);if(parents.size()!=1)break;
   node=parents[0].get<Stmt>();
  }
  node=ref;
  while(node) {
   auto parents=context.getParents(*node);if(parents.size()!=1){unsafe.insert(v);break;}
   auto *parent=parents[0].get<Stmt>();
   if(isa_and_nonnull<ParenExpr>(parent)){node=parent;continue;}
   // *&slot reads the slot without exposing its address. Only builtin
   // operators and parentheses may intervene; an actual escape stays unsafe.
   if(auto *address=dyn_cast_or_null<UnaryOperator>(parent);address && address->getOpcode()==UO_AddrOf) {
    const Stmt *use=address;
    while(use) {
     auto users=context.getParents(*use);if(users.size()!=1)break;
     auto *user=users[0].get<Stmt>();
     if(isa_and_nonnull<ParenExpr>(user)){use=user;continue;}
     if(auto *load=dyn_cast_or_null<UnaryOperator>(user);load && load->getOpcode()==UO_Deref) {
      node=load;use=nullptr;
     }
     break;
    }
    if(!use)continue;
   }
   auto *cast=dyn_cast_or_null<ImplicitCastExpr>(parent);
   if(!cast || cast->getCastKind()!=CK_LValueToRValue)unsafe.insert(v);
   break;
  }
  reads[v].push_back(ref);return true;
 }
public:
 PointerValues(FunctionDecl *f,CFG &graph,CFGDomTree &d):context(f->getASTContext()),owner(f),dominance(d) {
  for(auto *block:graph) {
   unsigned index=0;
   for(auto &element:*block)if(auto statement=element.getAs<CFGStmt>()) {
    auto *s=statement->getStmt();Point here{block,index++};
    if(!points.emplace(s,here).second)ambiguous.insert(s);
    if(auto *decl=dyn_cast<DeclStmt>(s))for(auto *item:decl->decls())if(auto *v=dyn_cast<VarDecl>(item)) {
     if(v->hasInit() && !initializers.emplace(v,here).second)repeated.insert(v);
     if(!decl->isSingleDecl())scalarUnsafe.insert(v);
    }
   }
  }
  TraverseStmt(f->getBody());
 }
 J::Array scalarVariables()const {
  J::Array variables;
  for(auto *v:scalars) {
   auto *reference=DeclRefExpr::Create(context,NestedNameSpecifierLoc(),SourceLocation(),const_cast<VarDecl *>(v),false,
     v->getLocation(),v->getType(),VK_LValue);
   bool trackable=!v->hasGlobalStorage() && !v->getType().isVolatileQualified() &&
    !v->hasAttr<AsmLabelAttr>() && !scalarUnsafe.count(v);
   variables.push_back(J::Object{{"value",value(context,reference,owner)},
    {"trackable",trackable && !scalarAddresses.count(v)},
    {"address_trackable",trackable && scalarAddresses.count(v) && !v->getType().isConstQualified()}});
  }
  return variables;
 }
 bool stableParameter(const VarDecl *v)const {
  return v->getDeclContext()==owner && v->getType()->isPointerType() &&
   !v->getType().isVolatileQualified() && !v->hasAttr<AsmLabelAttr>() &&
   !v->hasAttr<CleanupAttr>() && !unsafe.count(v);
 }
 bool stableLocal(const VarDecl *v) {
  if(!v->hasLocalStorage() || !stableParameter(v) || repeated.count(v) || !v->getLocation().isValid())return false;
  auto found=initializers.find(v);if(found==initializers.end())return false;
  auto init=found->second;if(!dominance.getBase().isReachableFromEntry(init.block))return false;
  for(auto *read:reads[v]) {
   auto use=point(read);
   if(!use || !dominance.getBase().isReachableFromEntry(use->block) ||
      !dominance.dominates(init.block,use->block) || (init.block==use->block && init.index>=use->index))return false;
  }
  return true;
 }
};

struct SourceContextMarker {
 SourceLocation location;std::string effect;J::Value resource=nullptr;bool shared=false;
};

inline J::Object cfg(FunctionDecl *f,llvm::ArrayRef<SourceContextMarker> markers={}) {
 auto &c=f->getASTContext();CFG::BuildOptions options;options.setAllAlwaysAdd();options.AddImplicitDtors=true;options.AddLifetime=true;
 auto graph=CFG::buildCFG(f,f->getBody(),&c,options);
 if(!graph)return J::Object{{"complete",false},{"reason","source CFG unavailable"}};
 CFGDomTree dominance(graph.get());PointerValues pointers(f,*graph,dominance);
 J::Array blocks,parameters;std::set<size_t> boundMarkers;
 std::map<size_t,const CFGBlock *> markerBlocks;
 auto matches=[&](SourceLocation point,SourceLocation marker) {
  if(point.isInvalid() || marker.isInvalid())return false;
  auto &sm=c.getSourceManager();
  if(!marker.isMacroID())return sm.getExpansionLoc(point)==marker;
  // Keep the exact invocation inside an enclosing macro. An empty nested
  // diagnostic still contributes CFG points from its own expansion; follow
  // that expansion chain without merging other tokens of the outer macro.
  while(point.isMacroID()) {
   if(point==marker)return true;
   point=sm.getImmediateExpansionRange(point).getBegin();
  }
  return point==marker;
 };
 if(!markers.empty()) {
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
 for(auto *p:f->parameters()) {
  auto parameter=type(c,p->getType());parameter["stable_pointer"]=pointers.stableParameter(p);
  parameters.push_back(std::move(parameter));
 }
 for(auto *block:*graph) {
  J::Array events,successors;bool containsTerminator=false;
  for(auto edge:block->succs())if(auto *next=edge.getReachableBlock())successors.push_back(next->getBlockID());
  for(auto &element:*block) {
   auto statement=element.getAs<CFGStmt>();
   if(!statement) {
    if(auto ended=element.getAs<CFGLifetimeEnds>()) {
     auto *v=ended->getVarDecl();
     if(v->getType()->isIntegerType())events.push_back(J::Object{{"operation","end_scalar_lifetime"},
      {"name",v->getNameAsString()},{"declaration_id",int64_t(v->getLocation().getRawEncoding())}});
    }
    if(auto cleanup=element.getAs<CFGCleanupFunction>())
     events.push_back(cleanupCall(c,cleanup->getVarDecl(),f));
    else if(element.getAs<CFGImplicitDtor>())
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
    J::Object obligation{{"operation","context"},{"effect",markers[i].effect},
     {"source",location(c,marker)},{"offset",int64_t(sm.getFileOffset(sm.getExpansionLoc(marker)))}};
    if(markers[i].effect=="requires_resource" || markers[i].effect=="excludes_resource") {
     obligation["resource"]=J::Value(markers[i].resource);obligation["shared"]=markers[i].shared;
    }
    events.push_back(std::move(obligation));
    boundMarkers.insert(i);
   }
   // Compound assignments and increments read their lvalue as part of the
   // update, without a separate implicit lvalue-to-rvalue CFG statement.
   auto readUpdate=[&](const Expr *address,const Expr *update) {
    J::Object result{{"root","scalar_read"},{"type",type(c,address->getType())},
     {"expression_id",int64_t(update->getExprLoc().getRawEncoding())},{"address",value(c,address,f)}};
    events.push_back(J::Object{{"operation","load"},{"address",value(c,address,f)},
     {"result",J::Object(result)},{"source",location(c,update->getBeginLoc())},
     {"offset",int64_t(sm.getFileOffset(sm.getExpansionLoc(update->getBeginLoc())))}});
    return result;
   };
   if(auto *call=dyn_cast<CallExpr>(s)) {
    J::Array args;for(auto *a:call->arguments())args.push_back(value(c,a,f));
    event=callEvent(call->getDirectCallee(),value(c,call->getCallee(),f),std::move(args),value(c,call,f));
   } else if(auto *b=dyn_cast<BinaryOperator>(s);b && b->isAssignmentOp()) {
    event["operation"]="store";event["address"]=value(c,b->getLHS(),f);
    event["value"]=value(c,b->getRHS(),f);event["assignment"]=b->getOpcodeStr().str();
    // Assignment expressions produce the stored value, including a
    // bit-field's narrower precision, rather than rereading the lvalue.
    auto converted=[&](J::Value input) {
     auto destination=type(c,b->getLHS()->getType());
     if(auto *field=b->getLHS()->getSourceBitField())
      destination["value_bits"]=int64_t(field->getBitWidthValue(c));
     return J::Object{{"root","cast"},{"type",std::move(destination)},{"operand",std::move(input)}};
    };
    if(auto *compound=dyn_cast<CompoundAssignOperator>(b)) {
     auto before=readUpdate(compound->getLHS(),compound);
     J::Object promoted{{"root","cast"},{"type",type(c,compound->getComputationLHSType())},{"operand",std::move(before)}};
     J::Object operation{{"root","binary"},{"type",type(c,compound->getComputationResultType())},
      {"operation",compound->getOpcodeStr().drop_back().str()},
      {"left",std::move(promoted)},{"right",value(c,compound->getRHS(),f)}};
     event["updated_value"]=converted(std::move(operation));
    } else if(b->getType()->isIntegerType())event["value"]=converted(value(c,b->getRHS(),f));
    if(b->getType()->isIntegerType())event["result"]=value(c,b,f);
   } else if(auto *decl=dyn_cast<DeclStmt>(s)) {
    for(auto *d:decl->decls())if(auto *v=dyn_cast<VarDecl>(d))
     events.push_back(J::Object{{"operation","initialize"},{"name",v->getNameAsString()},
      {"source",location(c,v->getLocation())},{"declaration_id",int64_t(v->getLocation().getRawEncoding())},
      {"stable_pointer",pointers.stableLocal(v)},{"type",type(c,v->getType())},
      {"value",v->hasInit()?J::Value(value(c,v->getInit(),f)):J::Value(J::Object{{"root","unknown"},{"reason","uninitialized source local"}})}});
    continue;
   } else if(auto *cast=dyn_cast<ImplicitCastExpr>(s);cast && cast->getCastKind()==CK_LValueToRValue) {
    event["operation"]="load";event["address"]=value(c,cast->getSubExpr(),f);
    if(cast->getType()->isIntegerType())event["result"]=value(c,cast,f);
   } else if(auto *u=dyn_cast<UnaryOperator>(s);u && u->isIncrementDecrementOp()) {
    readUpdate(u->getSubExpr(),u);
    event["operation"]="store";event["address"]=value(c,u->getSubExpr(),f);event["assignment"]=UnaryOperator::getOpcodeStr(u->getOpcode()).str();
   } else if(auto *assembly=dyn_cast<AsmStmt>(s)) {
    for(auto &assemblyEvent:assemblyEvents(c,assembly,f))events.push_back(std::move(assemblyEvent));
    continue;
   }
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
   for(auto &assemblyEvent:assemblyEvents(c,assembly,f))events.push_back(std::move(assemblyEvent));
  J::Object row{{"id",block->getBlockID()},{"events",std::move(events)},{"successors",std::move(successors)}};
  if(auto *condition=dyn_cast_or_null<Expr>(block->getTerminatorCondition())) {
   row["condition"]=value(c,condition,f);
   auto *terminator=block->getTerminatorStmt();
   auto *logical=dyn_cast_or_null<BinaryOperator>(terminator);
   if(block->succ_size()==2 && ((logical && logical->isLogicalOp()) || isa_and_nonnull<IfStmt>(terminator) || isa_and_nonnull<WhileStmt>(terminator) ||
      isa_and_nonnull<ForStmt>(terminator) || isa_and_nonnull<DoStmt>(terminator))) {
    J::Array edges;unsigned index=0;
    for(auto edge:block->succs()) {
     if(auto *next=edge.getReachableBlock())edges.push_back(J::Object{{"successor",next->getBlockID()},{"truth",index==0}});
     ++index;
    }
    row["condition_edges"]=std::move(edges);
   }
  }
  if(auto *terminator=block->getTerminatorStmt())row["terminator"]=terminator->getStmtClassName();
  if(auto *label=dyn_cast_or_null<CaseStmt>(block->getLabel()))row["case_value"]=value(c,label->getLHS(),f);
  else if(isa_and_nonnull<DefaultStmt>(block->getLabel()))row["default_case"]=true;
  blocks.push_back(std::move(row));
 }
 return J::Object{{"complete",true},{"entry",graph->getEntry().getBlockID()},{"exit",graph->getExit().getBlockID()},
  {"parameters",std::move(parameters)},{"return_type",type(c,f->getReturnType())},
  {"scalar_variables",pointers.scalarVariables()},{"context_markers_complete",boundMarkers.size()==markers.size()},
  {"blocks",std::move(blocks)}};
}
} // namespace ebpfos::contexts
