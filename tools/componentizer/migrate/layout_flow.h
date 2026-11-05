// SPDX-License-Identifier: GPL-2.0-only
// Source facts for layout populations and opaque lifetime calls. No tier choice.
#ifndef EBPFOS_LAYOUT_FLOW_H
#define EBPFOS_LAYOUT_FLOW_H
#include "clang/AST/Attr.h"
#include "clang/AST/ParentMapContext.h"
#include "clang/AST/RecordLayout.h"
#include <sstream>
#include <optional>
#include <vector>
#include "../source_identity.h"

class LayoutFlow : public clang::RecursiveASTVisitor<LayoutFlow> {
 using Tokens=std::set<std::string>;
 clang::CompilerInstance &compiler;clang::ASTContext &context;
 const clang::FunctionDecl *function=nullptr;
 std::map<const clang::ValueDecl *,Tokens> aliases;
 std::map<const clang::CallExpr *,std::string> callIDs;
 std::map<const clang::FunctionDecl *,llvm::json::Object> functions;
 std::map<const clang::RecordDecl *,std::string> records;
 llvm::json::Array storage,globalStores,globalViews;
 bool changed=false,collect=false;
 llvm::json::Object identity(clang::SourceLocation location,llvm::StringRef name) {
  return ebpfos::sourceIdentity(compiler,location,name,true);
 }
 std::string key(clang::SourceLocation location,llvm::StringRef name) {
  auto row=identity(location,name);
  return row.getString("debug_file")->str()+":"+std::to_string(*row.getInteger("line"))+":"+
   std::to_string(*row.getInteger("column"))+":"+name.str();
 }
 std::string functionID(const clang::FunctionDecl *decl) {
  if(auto *body=decl->getDefinition())decl=body;
  auto id=key(decl->getLocation(),decl->getNameAsString());
  // Header-local bodies can have different configured definitions in each TU.
  if(!decl->isExternallyVisible()) {
   auto &sm=compiler.getSourceManager();
   id+="@"+key(sm.getLocForStartOfFile(sm.getMainFileID()),"");
  }
  return id;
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
 struct Dimension {std::optional<uint64_t> count,stride;};
 void storageViews(clang::QualType type,uint64_t offset,
   std::vector<Dimension> dimensions,std::vector<std::string> path,
   std::vector<std::string> alternatives,llvm::json::Array &views) {
  if(type.isNull())return;type=type.getCanonicalType();
  if(auto *atomic=type->getAs<clang::AtomicType>())type=atomic->getValueType();
  if(auto *array=context.getAsArrayType(type)) {
   auto element=array->getElementType();Dimension dimension;
   if(auto *fixed=llvm::dyn_cast<clang::ConstantArrayType>(array))dimension.count=fixed->getSize().getZExtValue();
   if(!element->isIncompleteType()&&!element->isVariablyModifiedType())dimension.stride=context.getTypeSize(element);
   dimensions.push_back(dimension);
   storageViews(element,offset,std::move(dimensions),std::move(path),std::move(alternatives),views);return;
  }
  // A pointer names another allocation, never an embedded population.
  auto *recordType=type->getAs<clang::RecordType>();if(!recordType)return;
  auto *record=recordType->getDecl()->getDefinition();if(!record)return;
  llvm::json::Array shape,names,conditions;
  for(auto dimension:dimensions)shape.push_back(llvm::json::Object{
   {"count",dimension.count?llvm::json::Value(*dimension.count):llvm::json::Value(nullptr)},
   {"stride_bits",dimension.stride?llvm::json::Value(*dimension.stride):llvm::json::Value(nullptr)}});
  for(auto &name:path)names.push_back(name);for(auto &name:alternatives)conditions.push_back(name);
  views.push_back(llvm::json::Object{{"type",recordID(record)},{"offset_bits",offset},
   {"bytes",context.getTypeSizeInChars(type).getQuantity()},{"dimensions",std::move(shape)},
   {"path",std::move(names)},{"union_alternatives",std::move(conditions)}});
  auto &layout=context.getASTRecordLayout(record);unsigned index=0;
  for(auto *field:record->fields()) {
   unsigned current=index++;if(field->isBitField())continue;
   auto nextPath=path;nextPath.push_back(field->getNameAsString());auto nextAlternatives=alternatives;
   if(record->isUnion())nextAlternatives.push_back(key(field->getLocation(),field->getName()));
   storageViews(field->getType(),offset+layout.getFieldOffset(current),dimensions,
    std::move(nextPath),std::move(nextAlternatives),views);
  }
 }
 bool pointerSlot(clang::QualType type) {
  while(auto *array=context.getAsArrayType(type))type=array->getElementType();
  return type->isPointerType();
 }
 std::string callID(const clang::CallExpr *call) {
  auto found=callIDs.find(call);if(found!=callIDs.end())return found->second;
  auto id=key(call->getExprLoc(),"")+":call:"+std::to_string(callIDs.size());
  callIDs.emplace(call,id);return id;
 }
 Tokens tokens(const clang::Expr *expr) {
  if(!expr)return {};Tokens result=types(expr->getType());
  if(auto *ref=llvm::dyn_cast<clang::DeclRefExpr>(expr)) {
   auto found=aliases.find(ref->getDecl());if(found!=aliases.end())result.insert(found->second.begin(),found->second.end());
   if(auto *var=llvm::dyn_cast<clang::VarDecl>(ref->getDecl()))if(var->hasGlobalStorage()&&pointerSlot(var->getType()))
    result.insert(globalID(var));
   if(auto *target=llvm::dyn_cast<clang::FunctionDecl>(ref->getDecl())) {
    if(target->getDefinition())result.insert("f:"+functionID(target));
    else if(target->isExternallyVisible())result.insert("e:"+target->getNameAsString());
   }
  }
  if(auto *member=llvm::dyn_cast<clang::MemberExpr>(expr))
   if(auto *field=llvm::dyn_cast<clang::FieldDecl>(member->getMemberDecl()))if(pointerSlot(field->getType()))
    result.insert("s:"+recordID(field->getParent())+":"+key(field->getLocation(),field->getName()));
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
 std::string globalID(const clang::VarDecl *decl) {
  return "g:"+(decl->isExternallyVisible()?decl->getNameAsString():key(decl->getLocation(),decl->getName()));
 }
 void store(std::string slot,const Tokens &values) {
  llvm::json::Object row{{"slot",std::move(slot)},{"values",array(values)}};
  if(function)functions[function].getArray("stores")->push_back(std::move(row));else globalStores.push_back(std::move(row));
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
 std::string sourceFunctionID(const clang::FunctionDecl *decl) {return functionID(decl);}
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
  row["observed_slots"]=llvm::json::Array{};row["returns"]=llvm::json::Array{};row["stores"]=llvm::json::Array{};row["views"]=llvm::json::Array{};
  row["id"]=functionID(decl);row["external"]=decl->isExternallyVisible();row["calls"]=llvm::json::Array{};
  llvm::json::Array parameters;
  for(auto *param:decl->parameters())parameters.push_back(array(types(param->getType())));
  row["parameters"]=std::move(parameters);functions[decl]=std::move(row);
  clang::RecursiveASTVisitor<LayoutFlow>::TraverseStmt(decl->getBody());
  aliases=std::move(saved);callIDs=std::move(savedCalls);function=previous;collect=false;return true;
 }
 bool VisitVarDecl(clang::VarDecl *decl) {
  if(function)merge(decl,tokens(decl->getInit()));
  if(function&&!collect)return true;
  if(decl->hasGlobalStorage()&&pointerSlot(decl->getType())&&decl->hasInit())store(globalID(decl),tokens(decl->getInit()));
  Tokens population;std::set<const clang::Type *> seen;types(decl->getType(),population,seen,false);
  if(population.empty())return true;
  auto row=identity(decl->getLocation(),decl->getNameAsString());row["types"]=array(population);
  auto &sm=compiler.getSourceManager();
  row["translation_unit"]=identity(sm.getLocForStartOfFile(sm.getMainFileID()),"").getString("debug_file")->str();
  llvm::json::Array views;storageViews(decl->getType(),0,{},{},{},views);
  row["record_views"]=std::move(views);
  row["thread_local"]=decl->getTLSKind()!=clang::VarDecl::TLS_None;
  row["local_static"]=decl->isStaticLocal();
  row["duration"]=decl->hasGlobalStorage()?"static":"automatic";
  row["definition"]=decl->isThisDeclarationADefinition()!=clang::VarDecl::DeclarationOnly;
  if(function)row["function"]=functionID(function);
  if(!decl->getType()->isIncompleteType()&&!decl->getType()->isVariableArrayType())
   row["bytes"]=context.getTypeSizeInChars(decl->getType()).getQuantity();
  storage.push_back(std::move(row));return true;
 }
 bool VisitBinaryOperator(clang::BinaryOperator *expr) {
  if(!function||!expr->isAssignmentOp())return true;
  auto *left=expr->getLHS()->IgnoreParenImpCasts();auto values=tokens(expr->getRHS());
  if(auto *ref=llvm::dyn_cast<clang::DeclRefExpr>(left))merge(ref->getDecl(),values);
  if(collect&&left->getType()->isPointerType()) {
   while(auto *element=llvm::dyn_cast<clang::ArraySubscriptExpr>(left))left=element->getBase()->IgnoreParenImpCasts();
   if(auto *ref=llvm::dyn_cast<clang::DeclRefExpr>(left)) {
    if(auto *var=llvm::dyn_cast<clang::VarDecl>(ref->getDecl()))if(var->hasGlobalStorage())store(globalID(var),values);
   } else if(auto *member=llvm::dyn_cast<clang::MemberExpr>(left)) {
    if(auto *field=llvm::dyn_cast<clang::FieldDecl>(member->getMemberDecl()))
     store("s:"+recordID(field->getParent())+":"+key(field->getLocation(),field->getName()),values);
   }
  }
  return true;
 }
 bool VisitCastExpr(clang::CastExpr *expr) {
  if(function&&!collect)return true;
  auto target=types(expr->getType());if(target.empty())return true;
  llvm::json::Object row{{"values",array(tokens(expr->getSubExpr()))},{"types",array(target)}};
  if(function)functions[function].getArray("views")->push_back(std::move(row));else globalViews.push_back(std::move(row));
  return true;
 }
 bool VisitMemberExpr(clang::MemberExpr *expr) {
  if(function&&collect)if(auto *field=llvm::dyn_cast<clang::FieldDecl>(expr->getMemberDecl()))if(pointerSlot(field->getType()))
   functions[function].getArray("observed_slots")->push_back("s:"+recordID(field->getParent())+":"+key(field->getLocation(),field->getName()));
  return true;
 }
 bool VisitDeclRefExpr(clang::DeclRefExpr *expr) {
  if(function&&collect)if(auto *var=llvm::dyn_cast<clang::VarDecl>(expr->getDecl()))if(var->hasGlobalStorage()&&pointerSlot(var->getType()))
   functions[function].getArray("observed_slots")->push_back(globalID(var));
  return true;
 }
 bool VisitInitListExpr(clang::InitListExpr *expr) {
  if((function&&!collect)||!expr->isSemanticForm())return true;
  auto *type=expr->getType()->getAs<clang::RecordType>();if(!type)return true;
  auto *record=type->getDecl()->getDefinition();if(!record)return true;
  unsigned index=0;
  for(auto *field:record->fields()) {
   if(expr->getType()->isUnionType()&&field!=expr->getInitializedFieldInUnion())continue;
   if(index>=expr->getNumInits())break;
   if(pointerSlot(field->getType()))store("s:"+recordID(record)+":"+key(field->getLocation(),field->getName()),tokens(expr->getInit(index)));
   ++index;
  }
  return true;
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
   llvm::json::Array sizes,ownership;
   if(auto *size=callee->getAttr<clang::AllocSizeAttr>()) {
    sizes.push_back(size->getElemSizeParam().getASTIndex());
    if(size->getNumElemsParam().isValid())sizes.push_back(size->getNumElemsParam().getASTIndex());
   }
   for(auto *effect:callee->specific_attrs<clang::OwnershipAttr>()) {
    llvm::json::Array parameters;for(auto parameter:effect->args())parameters.push_back(parameter.getASTIndex());
    ownership.push_back(llvm::json::Object{{"domain",effect->getModule()->getName()},
     {"kind",effect->isReturns()?"returns":effect->isTakes()?"takes":"holds"},{"parameters",std::move(parameters)}});
   }
   row["effects"]=llvm::json::Object{{"fresh_result",callee->hasAttr<clang::RestrictAttr>()},
    {"size_parameters",std::move(sizes)},{"ownership",std::move(ownership)}};
  } else {
   row["indirect"]=true;row["callee_values"]=array(tokens(call->getCallee()));
  }
  functions[function].getArray("calls")->push_back(std::move(row));return true;
 }
 llvm::json::Object finish() {
  llvm::json::Array rows,recordRows;
  for(auto &[decl,row]:functions)rows.push_back(std::move(row));
  for(auto &[decl,id]:records) {auto row=identity(decl->getLocation(),decl->getNameAsString());row["id"]=id;recordRows.push_back(std::move(row));}
  return llvm::json::Object{{"schema",1},{"functions",std::move(rows)},{"storage",std::move(storage)},
   {"global_stores",std::move(globalStores)},{"global_views",std::move(globalViews)},
   {"records",std::move(recordRows)},
   {"scope","source storage and typed/parameter flow into calls; opaque calls and indirect targets are obligations, not allocator or lifetime proofs"}};
 }
};
#endif
