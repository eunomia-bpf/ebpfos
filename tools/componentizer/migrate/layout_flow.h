// SPDX-License-Identifier: GPL-2.0-only
// Source facts for layout populations and opaque lifetime calls. No tier choice.
#ifndef EBPFOS_LAYOUT_FLOW_H
#define EBPFOS_LAYOUT_FLOW_H
#include "clang/AST/ParentMapContext.h"
#include <sstream>

class LayoutFlow : public clang::RecursiveASTVisitor<LayoutFlow> {
 using Tokens=std::set<std::string>;
 clang::CompilerInstance &compiler;clang::ASTContext &context;
 const clang::FunctionDecl *function=nullptr;
 std::map<const clang::ValueDecl *,Tokens> aliases;
 std::map<const clang::CallExpr *,std::string> callIDs;
 std::map<const clang::FunctionDecl *,llvm::json::Object> functions;
 std::map<const clang::RecordDecl *,std::string> records;
 llvm::json::Array storage;
 bool changed=false,collect=false;
 llvm::json::Object identity(clang::SourceLocation location,llvm::StringRef name) {
  auto &sm=compiler.getSourceManager();location=sm.getExpansionLoc(location);
  llvm::SmallString<256> file(sm.getFilename(location));
  for(auto &mapping:llvm::reverse(compiler.getCodeGenOpts().DebugPrefixMap))
   if(llvm::sys::path::replace_path_prefix(file,mapping.first,mapping.second))break;
  return llvm::json::Object{{"name",name.str()},{"file",sm.getFilename(location)},
   {"debug_file",file.str().str()},{"line",sm.getSpellingLineNumber(location)},
   {"column",sm.getSpellingColumnNumber(location)}};
 }
 std::string key(clang::SourceLocation location,llvm::StringRef name) {
  auto row=identity(location,name);
  return row.getString("debug_file")->str()+":"+std::to_string(*row.getInteger("line"))+":"+
   std::to_string(*row.getInteger("column"))+":"+name.str();
 }
 std::string functionID(const clang::FunctionDecl *decl) {
  if(auto *body=decl->getDefinition())decl=body;
  return key(decl->getLocation(),decl->getNameAsString());
 }
 void types(clang::QualType type,Tokens &result,std::set<const clang::Type *> &seen,bool pointer=true) {
  if(type.isNull())return;type=type.getCanonicalType();
  if(!seen.insert(type.getTypePtr()).second)return;
  if(type->isPointerType()||type->isReferenceType()) {
   if(pointer)types(type->getPointeeType(),result,seen);return;
  }
  if(auto *array=context.getAsArrayType(type))return types(array->getElementType(),result,seen,pointer);
  if(auto *atomic=type->getAs<clang::AtomicType>())return types(atomic->getValueType(),result,seen,pointer);
  if(auto *record=type->getAs<clang::RecordType>())if(auto *decl=record->getDecl()->getDefinition()) {
   result.insert("t:"+recordID(decl));
   // Embedded records are populations too; pointer fields are separate slots.
   for(auto *field:decl->fields())types(field->getType(),result,seen,false);
  }
 }
 Tokens types(clang::QualType type) {Tokens result;std::set<const clang::Type *> seen;types(type,result,seen);return result;}
 std::string callID(const clang::CallExpr *call) {
  auto found=callIDs.find(call);if(found!=callIDs.end())return found->second;
  auto id=key(call->getExprLoc(),"")+":call:"+std::to_string(callIDs.size());
  callIDs.emplace(call,id);return id;
 }
 Tokens tokens(const clang::Expr *expr) {
  if(!expr)return {};Tokens result=types(expr->getType());
  if(auto *ref=llvm::dyn_cast<clang::DeclRefExpr>(expr)) {
   auto found=aliases.find(ref->getDecl());if(found!=aliases.end())result.insert(found->second.begin(),found->second.end());
  }
  // A call result is not an alias of every argument. Its typed use supplies
  // the result association separately, at that call site.
  if(auto *call=llvm::dyn_cast<clang::CallExpr>(expr))result.insert("c:"+callID(call));
  else for(auto *child:expr->children())
   if(auto *value=llvm::dyn_cast_or_null<clang::Expr>(child)) {
    auto next=tokens(value);result.insert(next.begin(),next.end());
   }
  return result;
 }
 void merge(const clang::ValueDecl *decl,const Tokens &value) {
  auto &current=aliases[decl];auto before=current.size();current.insert(value.begin(),value.end());changed|=before!=current.size();
 }
 static llvm::json::Array array(const Tokens &values) {
  llvm::json::Array result;for(auto &value:values)result.push_back(value);return result;
 }
 Tokens resultTypes(const clang::CallExpr *call) {
  auto result=types(call->getType());clang::DynTypedNode node=clang::DynTypedNode::create(*call);
  // Follow only value-preserving wrappers. A surrounding call's other
  // arguments must never contaminate this call's result association.
  for(;;) {
   auto parents=context.getParents(node);if(parents.size()!=1)break;
   auto parent=parents[0];
   if(auto *expr=parent.get<clang::Expr>()) {
    if(!llvm::isa<clang::CastExpr,clang::ParenExpr>(expr))break;
    auto next=types(expr->getType());result.insert(next.begin(),next.end());node=parent;
   } else break;
  }
  return result;
 }
public:
 LayoutFlow(clang::CompilerInstance &ci,clang::ASTContext &ctx):compiler(ci),context(ctx){}
 std::string recordID(const clang::RecordDecl *record) {
  if(auto *definition=record->getDefinition())record=definition;
  auto id=key(record->getLocation(),record->getKindName().str()+":"+record->getNameAsString());
  records[record]=id;return id;
 }
 bool TraverseFunctionDecl(clang::FunctionDecl *decl) {
  if(!decl->doesThisDeclarationHaveABody())return true;
  auto *previous=function;function=decl;auto saved=std::move(aliases);aliases.clear();auto savedCalls=std::move(callIDs);callIDs.clear();
  for(unsigned i=0;i<decl->getNumParams();++i)aliases[decl->getParamDecl(i)].insert("p:"+std::to_string(i));
  collect=false;
  // Finite unions over source declarations, independent of statement order.
  do {changed=false;clang::RecursiveASTVisitor<LayoutFlow>::TraverseStmt(decl->getBody());}while(changed);
  collect=true;auto row=identity(decl->getLocation(),decl->getNameAsString());
  row["returns"]=llvm::json::Array{};row["id"]=functionID(decl);row["external"]=decl->isExternallyVisible();row["calls"]=llvm::json::Array{};
  llvm::json::Array parameters;
  for(auto *param:decl->parameters())parameters.push_back(array(types(param->getType())));
  row["parameters"]=std::move(parameters);functions[decl]=std::move(row);
  clang::RecursiveASTVisitor<LayoutFlow>::TraverseStmt(decl->getBody());
  aliases=std::move(saved);callIDs=std::move(savedCalls);function=previous;collect=false;return true;
 }
 bool VisitVarDecl(clang::VarDecl *decl) {
  if(function)merge(decl,tokens(decl->getInit()));
  if(function&&!collect)return true;
  Tokens population;std::set<const clang::Type *> seen;types(decl->getType(),population,seen,false);
  if(population.empty())return true;
  auto row=identity(decl->getLocation(),decl->getNameAsString());row["types"]=array(population);
  row["duration"]=decl->hasGlobalStorage()?"static":"automatic";
  row["definition"]=decl->isThisDeclarationADefinition()!=clang::VarDecl::DeclarationOnly;
  if(function)row["function"]=functionID(function);
  if(!decl->getType()->isIncompleteType()&&!decl->getType()->isVariableArrayType())
   row["bytes"]=context.getTypeSizeInChars(decl->getType()).getQuantity();
  storage.push_back(std::move(row));return true;
 }
 bool VisitBinaryOperator(clang::BinaryOperator *expr) {
  if(function&&expr->isAssignmentOp())if(auto *ref=llvm::dyn_cast<clang::DeclRefExpr>(expr->getLHS()->IgnoreParenImpCasts()))
   merge(ref->getDecl(),tokens(expr->getRHS()));return true;
 }
 bool VisitReturnStmt(clang::ReturnStmt *stmt) {
  if(function&&collect)for(auto &token:tokens(stmt->getRetValue()))functions[function].getArray("returns")->push_back(token);return true;
 }
 bool VisitCallExpr(clang::CallExpr *call) {
  if(!function||!collect)return true;
  auto row=identity(call->getExprLoc(),"");row["id"]=callID(call);llvm::json::Array arguments;
  for(auto *arg:call->arguments())arguments.push_back(array(tokens(arg)));
  row["arguments"]=std::move(arguments);row["result_types"]=array(resultTypes(call));
  if(auto *callee=call->getDirectCallee()) {
   row["symbol"]=callee->getNameAsString();row["external"]=callee->isExternallyVisible();
   if(callee->getDefinition())row["callee"]=functionID(callee);
  } else row["indirect"]=true;
  functions[function].getArray("calls")->push_back(std::move(row));return true;
 }
 llvm::json::Object finish() {
  llvm::json::Array rows,recordRows;
  for(auto &[decl,row]:functions)rows.push_back(std::move(row));
  for(auto &[decl,id]:records) {auto row=identity(decl->getLocation(),decl->getNameAsString());row["id"]=id;recordRows.push_back(std::move(row));}
  return llvm::json::Object{{"schema",1},{"functions",std::move(rows)},{"storage",std::move(storage)},
   {"records",std::move(recordRows)},
   {"scope","source storage and typed/parameter flow into calls; opaque calls and indirect targets are obligations, not allocator or lifetime proofs"}};
 }
};
#endif
