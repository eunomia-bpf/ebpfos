// SPDX-License-Identifier: GPL-2.0-only
// Nominal C records and their users, before LLVM merges equal layouts.
#include "clang/AST/Attr.h"
#include "clang/AST/ParentMapContext.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Basic/CodeGenOptions.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "clang/Lex/Lexer.h"
#include "clang/Rewrite/Core/Rewriter.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include <functional>
#include <map>
#include <optional>
#include <vector>
#include <set>
using namespace clang;
namespace {
struct Population {
 const RecordDecl *record;
 std::set<const VarDecl *> objects;
 std::set<const FunctionDecl *> users;
 std::set<std::string> failures;
 unsigned members=0, fills=0, first=0, second=0;
};
class Consumer : public ASTConsumer, public RecursiveASTVisitor<Consumer> {
 CompilerInstance &compiler;
 std::string output;
 std::string rewritten;
 ASTContext *context=nullptr;
 const FunctionDecl *function=nullptr;
 std::map<const RecordDecl *,Population> populations;
 std::set<const RecordDecl *> knownRecords;
 std::map<const RecordDecl *,std::set<const RecordDecl *>> parents, contains;
 void recordLeaves(QualType type,std::set<const Type *> &seen,std::set<const RecordDecl *> &result) {
  if(type.isNull())return;
  type=type.getCanonicalType();if(!seen.insert(type.getTypePtr()).second)return;
  if(auto *r=definition(type)){result.insert(r);return;}
  if(type->isPointerType() || type->isReferenceType())recordLeaves(type->getPointeeType(),seen,result);
  else if(auto *a=context->getAsArrayType(type))recordLeaves(a->getElementType(),seen,result);
  else if(auto *a=type->getAs<AtomicType>())recordLeaves(a->getValueType(),seen,result);
  else if(auto *f=type->getAs<FunctionProtoType>()) {
   recordLeaves(f->getReturnType(),seen,result);
   for(auto parameter:f->param_types())recordLeaves(parameter,seen,result);
  }
 }
 void indexRecord(const RecordDecl *record) {
  if(!knownRecords.insert(record).second)return;
  for(auto *field:record->fields()) {
   std::set<const Type *> seen;std::set<const RecordDecl *> children;
   recordLeaves(field->getType(),seen,children);
   for(auto *child:children){parents[child].insert(record);indexRecord(child);}
  }
 }
 void propagate() {
  std::vector<std::pair<const RecordDecl *,const RecordDecl *>> queue;
  for(auto &[r,p]:populations)contains[r].insert(r);
  for(auto &[r,types]:contains)for(auto *type:types)queue.emplace_back(r,type);
  for(unsigned i=0;i<queue.size();++i) {
   auto [record,type]=queue[i];
   for(auto *parent:parents[record])if(contains[parent].insert(type).second)queue.emplace_back(parent,type);
  }
 }
 const RecordDecl *definition(QualType type) {
  if(type.isNull())return nullptr;
  auto *record=type.getCanonicalType()->getAs<RecordType>();
  return record?record->getDecl()->getDefinition():nullptr;
 }
 void related(QualType type,std::set<const Type *> &seen,
              const std::function<void(Population &,bool)> &visit,bool indirect=false) {
  if(type.isNull())return;
  type=type.getCanonicalType();if(!seen.insert(type.getTypePtr()).second)return;
  if(auto *record=definition(type)) {
   if(!knownRecords.count(record)){indexRecord(record);propagate();}
   for(auto *target:contains[record])visit(populations.at(target),indirect || target!=record);
  } else if(type->isPointerType() || type->isReferenceType())
   related(type->getPointeeType(),seen,visit,true);
  else if(auto *array=context->getAsArrayType(type))related(array->getElementType(),seen,visit,true);
  else if(auto *atomic=type->getAs<AtomicType>())related(atomic->getValueType(),seen,visit,true);
  else if(auto *prototype=type->getAs<FunctionProtoType>()) {
   related(prototype->getReturnType(),seen,visit,true);
   for(auto parameter:prototype->param_types())related(parameter,seen,visit,true);
  }
 }
 void reject(QualType type,llvm::StringRef why) {
  std::set<const Type *> seen;
  related(type,seen,[&](Population &p,bool){p.failures.insert(why.str());});
 }
 SourceLocation location(const Decl *decl) const {
  return compiler.getSourceManager().getExpansionLoc(decl->getLocation());
 }
 llvm::json::Object identity(const Decl *decl,llvm::StringRef name) {
  auto &sm=compiler.getSourceManager();auto loc=location(decl);
  llvm::SmallString<256> debugFile(sm.getFilename(loc));
  for(auto &mapping:llvm::reverse(compiler.getCodeGenOpts().DebugPrefixMap))
   if(llvm::sys::path::replace_path_prefix(debugFile,mapping.first,mapping.second))break;
  return llvm::json::Object{{"name",name},{"file",sm.getFilename(loc)},
          {"debug_file",debugFile.str().str()},
          {"line",sm.getSpellingLineNumber(loc)}};
 }
 bool directMember(const DeclRefExpr *reference) {
  const Stmt *node=reference;
  while(true) {
   auto parents=context->getParents(*node);if(parents.size()!=1)return false;
   if(auto *member=parents[0].get<MemberExpr>())return member->getBase()->IgnoreParenImpCasts()==reference;
   if(parents[0].get<UnaryExprOrTypeTraitExpr>())return true;
   if(auto *cast=parents[0].get<ImplicitCastExpr>()){node=cast;continue;}
   if(auto *paren=parents[0].get<ParenExpr>()){node=paren;continue;}
   return false;
  }
 }
 bool wholeFill(const DeclRefExpr *reference) {
  const Stmt *node=reference;
  while(true) {
   auto parents=context->getParents(*node);if(parents.size()!=1)return false;
   if(auto *call=parents[0].get<CallExpr>()) {
    auto *callee=call->getDirectCallee();
    if(!callee || !callee->getBuiltinID() || call->getNumArgs()!=3 ||
       (callee->getName()!="memset" && callee->getName()!="__builtin_memset"))return false;
    // This is only a source candidate. The paired LLVM analysis must require
    // an actual full-object memset intrinsic, not an opaque helper call.
    return call->getArg(0)->IgnoreParenImpCasts()==node || call->getArg(0)==node;
   }
   if(auto *unary=parents[0].get<UnaryOperator>()) {
    if(unary->getOpcode()!=UO_AddrOf)return false;node=unary;continue;
   }
   if(auto *cast=parents[0].get<ImplicitCastExpr>()){node=cast;continue;}
   if(auto *paren=parents[0].get<ParenExpr>()){node=paren;continue;}
   return false;
  }
 }
public:
 Consumer(CompilerInstance &ci,std::string path,std::string variant):compiler(ci),output(std::move(path)),rewritten(std::move(variant)){}
 bool TraverseFunctionDecl(FunctionDecl *decl) {
  const FunctionDecl *before=function;function=decl;
  bool result=RecursiveASTVisitor<Consumer>::TraverseFunctionDecl(decl);function=before;return result;
 }
 bool VisitVarDecl(VarDecl *decl) {
  std::set<const Type *> seen;
  related(decl->getType(),seen,[&](Population &p,bool indirect) {
   if(indirect){p.failures.insert("pointer_or_embedded_population");return;}
   if(isa<ParmVarDecl>(decl)){p.failures.insert("by_value_interface");return;}
   auto *canonical=decl->getCanonicalDecl();
   if(!decl->getDeclContext()->isFileContext()){p.failures.insert("stack_or_local_population");return;}
   if(decl->isThisDeclarationADefinition()==VarDecl::DeclarationOnly && !decl->getDefinition()){p.failures.insert("external_object");return;}
   p.objects.insert(canonical);
   if(decl->getFormalLinkage()!=Linkage::Internal || decl->getType().isConstQualified() ||
      decl->getTLSKind()!=VarDecl::TLS_None || decl->hasAttr<SectionAttr>())
    p.failures.insert("non_private_mutable_object");
  });return true;
 }
 bool VisitFunctionDecl(FunctionDecl *decl) {
  reject(decl->getReturnType(),"record_result_or_pointer_interface");
  for(auto *parameter:decl->parameters())reject(parameter->getType(),"record_parameter_or_pointer_interface");
  return true;
 }
 bool VisitCompoundLiteralExpr(CompoundLiteralExpr *expression) {
  reject(expression->getType(),"anonymous_or_temporary_population");return true;
 }
 bool VisitOffsetOfExpr(OffsetOfExpr *expression) {
  std::set<const Type *> seen;
  related(expression->getTypeSourceInfo()->getType(),seen,[&](Population &p,bool){
   if(function)p.users.insert(function->getCanonicalDecl());
   else p.failures.insert("non_function_layout_constant");
  });return true;
 }
 bool VisitCastExpr(CastExpr *expression) {
  if(expression->getType()->isPointerType())reject(expression->getType(),"record_pointer_cast");
  return true;
 }
 bool VisitDeclRefExpr(DeclRefExpr *reference) {
  auto *object=dyn_cast<VarDecl>(reference->getDecl());if(!object)return true;
  auto *record=definition(object->getType());auto found=populations.find(record);
  if(found==populations.end())return true;
  if(function)found->second.users.insert(function->getCanonicalDecl());
  if(directMember(reference))++found->second.members;
  else if(wholeFill(reference))++found->second.fills;
  else found->second.failures.insert("whole_object_or_address_escape");
  return true;
 }
 void HandleTranslationUnit(ASTContext &ctx) override {
  context=&ctx;auto &sm=compiler.getSourceManager();
  // Main-file tag declarations have TU-local nominal identity. Public/header
  // records need cross-TU lifetime analysis and remain outside this rule.
  for(auto *decl:ctx.getTranslationUnitDecl()->decls())if(auto *record=dyn_cast<RecordDecl>(decl)) {
   if(!record->isCompleteDefinition() || record->isUnion() || !record->getIdentifier() ||
      !sm.isWrittenInMainFile(sm.getSpellingLoc(record->getLocation())))continue;
   Population p{record};std::vector<const FieldDecl *> fields;
   if(!sm.isWrittenInMainFile(sm.getSpellingLoc(record->getCanonicalDecl()->getLocation())))
    p.failures.insert("header_forward_declaration");
   for(auto *field:record->fields())fields.push_back(field);
   if(fields.size()<2)continue;
   if(record->hasAttrs())p.failures.insert("record_attributes");
   uint64_t largest=0;
   for(unsigned i=0;i<fields.size();++i) {
    auto *a=fields[i];
    if(a->isBitField() || a->hasAttrs() || !a->getType()->isIntegerType() ||
       a->getBeginLoc().isMacroID() || a->getEndLoc().isMacroID()) {
     p.failures.insert("unsupported_field_declaration");continue;
    }
    for(unsigned j=i+1;j<fields.size();++j) {
     auto *b=fields[j];
     if(b->isBitField() || !b->getType()->isIntegerType())continue;
     auto size=ctx.getTypeSize(a->getType());
     if(size>largest && size==ctx.getTypeSize(b->getType()) &&
        ctx.getTypeAlign(a->getType())==ctx.getTypeAlign(b->getType())) {
      largest=size;p.first=i;p.second=j;
     }
    }
   }
   if(!largest)p.failures.insert("no_equal_integer_field_pair");
   populations.emplace(record,std::move(p));
  }
  for(auto *decl:ctx.getTranslationUnitDecl()->decls())if(auto *record=dyn_cast<RecordDecl>(decl))
   if(auto *complete=record->getDefinition())indexRecord(complete);
  propagate();
  TraverseDecl(ctx.getTranslationUnitDecl());
  llvm::json::Array rows;unsigned candidates=0;
  Rewriter rewrite(sm,compiler.getLangOpts());bool rewriteFailed=false;
  for(auto &[record,p]:populations) {
   if(p.objects.empty())p.failures.insert("no_direct_private_population");
   llvm::json::Array objects,users,failures,fields;
   for(auto *object:p.objects)objects.push_back(identity(object,object->getName()));
   for(auto *user:p.users)users.push_back(identity(user,user->getName()));
   for(auto &failure:p.failures)failures.push_back(failure);
   for(auto *field:record->fields())fields.push_back(llvm::json::Object{
    {"name",field->getName()},{"bits",int64_t(field->getType()->isIncompleteType()?0:ctx.getTypeSize(field->getType()))}});
   if(p.failures.empty()) {
    ++candidates;
    if(!rewritten.empty()) {
     // Reordering declarations preserves named initializers and uniform zero
     // initialization. Positional values would change their field meanings.
     for(auto *object:p.objects)if(auto *initial=object->getAnyInitializer()) {
      bool named=false,zero=false;
      if(auto *list=dyn_cast<InitListExpr>(initial->IgnoreParenImpCasts())) {
       if(auto *syntax=list->getSyntacticForm())list=syntax;
       named=true;
       for(auto *value:list->inits())named&=isa<DesignatedInitExpr>(value);
      }
      Expr::EvalResult value;
      if(initial->EvaluateAsRValue(value,ctx) && value.Val.isStruct()) {
       zero=true;
       for(unsigned i=0;i<value.Val.getStructNumFields();++i) {
        auto &field=value.Val.getStructField(i);
        zero&=field.isInt() && field.getInt().isZero();
       }
      }
      if(!named && !zero)rewriteFailed=true;
     }
     std::vector<const FieldDecl *> declarations;
     for(auto *field:record->fields())declarations.push_back(field);
     auto range=[&](const FieldDecl *field)->std::optional<CharSourceRange> {
      auto end=Lexer::findLocationAfterToken(field->getEndLoc(),tok::semi,sm,compiler.getLangOpts(),false);
      if(end.isInvalid())return std::nullopt;
      return CharSourceRange::getCharRange(field->getBeginLoc(),end);
     };
     auto a=range(declarations[p.first]),b=range(declarations[p.second]);
     if(!a || !b || sm.getFileOffset(a->getEnd())>sm.getFileOffset(b->getBegin()))rewriteFailed=true;
     else {
      auto left=Lexer::getSourceText(*a,sm,compiler.getLangOpts()).str();
      auto right=Lexer::getSourceText(*b,sm,compiler.getLangOpts()).str();
      rewriteFailed|=rewrite.ReplaceText(*a,right)||rewrite.ReplaceText(*b,left);
     }
    }
   }
   auto row=identity(record,record->getName());row["bytes"]=int64_t(ctx.getTypeSize(ctx.getRecordType(record))/8);
   row["objects"]=std::move(objects);row["users"]=std::move(users);row["fields"]=std::move(fields);
   row["refusals"]=std::move(failures);row["member_uses"]=p.members;row["whole_fill_candidates"]=p.fills;
   row["swap_first"]=p.first;row["swap_second"]=p.second;row["source_candidate"]=p.failures.empty();rows.push_back(std::move(row));
  }
  std::error_code error;llvm::raw_fd_ostream out(output,error);
  if(error){auto id=compiler.getDiagnostics().getCustomDiagID(DiagnosticsEngine::Error,"%0");compiler.getDiagnostics().Report(id)<<error.message();return;}
  out<<llvm::json::Value(llvm::json::Object{{"records",std::move(rows)},{"source_candidates",candidates},
   {"scope","nominal C discovery; LLVM accesses, assembly, live bindings and execution contexts still require checks"}})<<'\n';
  if(!rewritten.empty()) {
   if(rewriteFailed || !candidates) {
    auto id=compiler.getDiagnostics().getCustomDiagID(DiagnosticsEngine::Error,"field reorder requires independent declarations and named or zero initializers");
    compiler.getDiagnostics().Report(id);return;
   }
   llvm::raw_fd_ostream changed(rewritten,error);
   if(error){auto id=compiler.getDiagnostics().getCustomDiagID(DiagnosticsEngine::Error,"%0");compiler.getDiagnostics().Report(id)<<error.message();return;}
   rewrite.getEditBuffer(sm.getMainFileID()).write(changed);
  }
 }
};
class Action : public PluginASTAction {
 std::string output;
 std::string rewritten;
 bool ParseArgs(const CompilerInstance &,const std::vector<std::string> &args) override {
  if(args.empty() || args.size()>2)return false;output=args[0];if(args.size()==2)rewritten=args[1];return true;
 }
 std::unique_ptr<ASTConsumer> CreateASTConsumer(CompilerInstance &ci,llvm::StringRef) override {
  return std::make_unique<Consumer>(ci,output,rewritten);
 }
 ActionType getActionType() override{return CmdlineBeforeMainAction;}
};
}
static FrontendPluginRegistry::Add<Action> registration("ebpfos-source-population","read nominal private C record populations");
