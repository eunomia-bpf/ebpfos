// SPDX-License-Identifier: GPL-2.0-only
// Nominal source type users, including interfaces and folded layout constants.
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Basic/CodeGenOptions.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include <map>
#include <set>
#include "layout_flow.h"
using namespace clang;
namespace {
class Users : public ASTConsumer,public RecursiveASTVisitor<Users> {
 CompilerInstance &compiler;std::string output;std::set<std::string> selected;
 ASTContext *context=nullptr;const FunctionDecl *function=nullptr;
 std::set<const Type *> indexed;std::map<const Type *,std::set<const Type *>> parents;
 std::map<const FunctionDecl *,std::set<const Type *>> uses;
 std::map<const RecordDecl *,const Type *> records;
 std::set<const Type *> outside;bool assembly=false;
 const Type *index(QualType type) {
  if(type.isNull())return nullptr;type=type.getCanonicalType();auto *node=type.getTypePtr();
  if(!indexed.insert(node).second)return node;
  auto edge=[&](QualType child){if(auto *next=index(child))parents[next].insert(node);};
  if(auto *r=type->getAs<RecordType>()) {
   if(auto *record=r->getDecl()->getDefinition()) {
    if(selected.empty()||selected.count(record->getNameAsString()))records[record]=node;
    for(auto *field:record->fields())edge(field->getType());
   }
  } else if(type->isPointerType()||type->isReferenceType())edge(type->getPointeeType());
  else if(auto *a=context->getAsArrayType(type))edge(a->getElementType());
  else if(auto *a=type->getAs<AtomicType>())edge(a->getValueType());
  else if(auto *f=type->getAs<FunctionProtoType>()) {
   edge(f->getReturnType());for(auto p:f->param_types())edge(p);
  }
  return node;
 }
 void observe(QualType type) {
  auto *node=index(type);if(!node)return;
  if(function)uses[function->getDefinition()].insert(node);else outside.insert(node);
 }
 llvm::json::Object identity(const Decl *decl,llvm::StringRef name) {
  auto &sm=compiler.getSourceManager();auto location=sm.getExpansionLoc(decl->getLocation());
  llvm::SmallString<256> file(sm.getFilename(location));
  for(auto &mapping:llvm::reverse(compiler.getCodeGenOpts().DebugPrefixMap))
   if(llvm::sys::path::replace_path_prefix(file,mapping.first,mapping.second))break;
  return llvm::json::Object{{"name",name.str()},{"file",sm.getFilename(location)},
   {"debug_file",file.str().str()},{"line",sm.getSpellingLineNumber(location)}};
 }
public:
 Users(CompilerInstance &ci,std::string out,std::set<std::string> names):compiler(ci),output(std::move(out)),selected(std::move(names)){}
 bool TraverseFunctionDecl(FunctionDecl *decl) {
  auto *previous=function;function=decl->doesThisDeclarationHaveABody()?decl:nullptr;
  if(function)observe(decl->getType());
  bool result=RecursiveASTVisitor<Users>::TraverseFunctionDecl(decl);function=previous;return result;
 }
 bool VisitRecordDecl(RecordDecl *decl){if(decl->isCompleteDefinition())index(context->getRecordType(decl));return true;}
 bool VisitVarDecl(VarDecl *decl){if(function)observe(decl->getType());else index(decl->getType());return true;}
 bool VisitExpr(Expr *expr){observe(expr->getType());return true;}
 bool VisitUnaryExprOrTypeTraitExpr(UnaryExprOrTypeTraitExpr *expr){observe(expr->getTypeOfArgument());return true;}
 bool VisitOffsetOfExpr(OffsetOfExpr *expr){observe(expr->getTypeSourceInfo()->getType());return true;}
 bool VisitAsmStmt(AsmStmt *){assembly=true;return true;}
 bool VisitFileScopeAsmDecl(FileScopeAsmDecl *){assembly=true;return true;}
 void HandleTranslationUnit(ASTContext &ctx) override {
  context=&ctx;TraverseDecl(ctx.getTranslationUnitDecl());llvm::json::Array result;
  LayoutFlow flow(compiler,ctx);flow.TraverseDecl(ctx.getTranslationUnitDecl());
  for(auto &[record,type]:records) {
   std::set<const Type *> containing{type};std::vector<const Type *> pending{type};
   for(unsigned i=0;i<pending.size();++i)for(auto *parent:parents[pending[i]])
    if(containing.insert(parent).second)pending.push_back(parent);
   llvm::json::Array users;
   for(auto &[decl,types]:uses)for(auto *used:types)if(containing.count(used)){
    auto user=identity(decl,decl->getNameAsString());user["id"]=flow.sourceFunctionID(decl);
    users.push_back(std::move(user));break;
   }
   bool external=false;for(auto *used:outside)external|=containing.count(used);
   auto row=identity(record,record->getNameAsString());row["users"]=std::move(users);
   row["id"]=flow.recordID(record);row["non_function_layout_use"]=external;result.push_back(std::move(row));
  }
  std::error_code error;llvm::raw_fd_ostream out(output,error);
  if(error){auto id=compiler.getDiagnostics().getCustomDiagID(DiagnosticsEngine::Error,"%0");compiler.getDiagnostics().Report(id)<<error.message();return;}
  out<<llvm::json::Value(llvm::json::Object{{"records",std::move(result)},{"source_flow",flow.finish()},{"assembly_complete",!assembly},
   {"scope","users in this configured C translation unit; population, ownership and other translation units remain obligations"}})<<'\n';
 }
};
class Action : public PluginASTAction {
 std::string output;std::set<std::string> selected;
 bool ParseArgs(const CompilerInstance &,const std::vector<std::string> &args) override {
  if(args.empty())return false;output=args[0];selected.insert(args.begin()+1,args.end());return true;
 }
 std::unique_ptr<ASTConsumer> CreateASTConsumer(CompilerInstance &ci,llvm::StringRef) override {
  return std::make_unique<Users>(ci,output,selected);
 }
 ActionType getActionType() override{return CmdlineBeforeMainAction;}
};
}
static FrontendPluginRegistry::Add<Action> registration("ebpfos-layout-users","read source users of changed layouts");
