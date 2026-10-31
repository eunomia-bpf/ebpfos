// SPDX-License-Identifier: GPL-2.0-only
// Preserve actual extern C types which Clang omits from DWARF.
// The LLVM source pass consumes these compile-time witnesses before lowering.
// Fixed-signature imports need the same source evidence as variadic imports:
// a reconstructed image type cannot recover C flexible-array declarations.
#include "clang/AST/Attr.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/Support/MD5.h"
#include <fstream>
#include <set>
using namespace clang;
namespace {
class Consumer:public ASTConsumer,public RecursiveASTVisitor<Consumer> {
 CompilerInstance &compiler;
 std::set<VarDecl *> seen;
 std::vector<VarDecl *> variables;
 std::set<FunctionDecl *> seenFunctions;
 std::vector<FunctionDecl *> functions;
 bool definitionsOnly;
 bool abiTypesOnly;
 void alignType(TypedefNameDecl *alias) {
  auto &context=compiler.getASTContext();
  auto type=context.getTypedefType(alias);
  if(type->isDependentType() || type->isIncompleteType() || !type->isRecordType())return;
  tagAlignment(alias,context.getTypeAlignInChars(type).getQuantity());
 }
 void tagAlignment(Decl *declaration,uint64_t bytes) {
  auto tag="bpf:abi-align:"+std::to_string(bytes);
  for(auto *attribute:declaration->specific_attrs<BTFDeclTagAttr>())
   if(attribute->getBTFDeclTag()==tag)return;
  declaration->addAttr(BTFDeclTagAttr::CreateImplicit(compiler.getASTContext(),tag));
 }
 std::set<std::string> selectedDefinitions;
 bool usableFunction(FunctionDecl *function) {
  if(!function || !function->hasPrototype() || function->getBuiltinID() ||
     !function->getIdentifier() || function->hasAttr<AnnotateAttr>() ||
     function->hasAttr<BTFDeclTagAttr>())return false;
  // A function-pointer type has no parameter declaration-tag slots.
  for(auto *parameter:function->parameters())
   if(parameter->hasAttr<AnnotateAttr>() || parameter->hasAttr<BTFDeclTagAttr>())return false;
  return true;
 }
public:
 explicit Consumer(CompilerInstance &c,bool definitions=false,std::set<std::string> selected={},bool abiOnly=false):
  compiler(c),definitionsOnly(definitions),abiTypesOnly(abiOnly),selectedDefinitions(std::move(selected)){}
 void HandleTagDeclDefinition(TagDecl *tag)override {
  // A data-only witness for retained native code must preserve its original
  // metadata format. Fresh ABI-producing native jobs opt in explicitly.
  if(definitionsOnly && !abiTypesOnly)return;
  auto *record=dyn_cast<RecordDecl>(tag);if(!record || record->isInvalidDecl())return;
  auto &context=compiler.getASTContext();auto type=context.getRecordType(record);
  if(type->isDependentType())return;
  tagAlignment(record,context.getTypeAlignInChars(type).getQuantity());
 }
 bool HandleTopLevelDecl(DeclGroupRef group)override {
  if(definitionsOnly && !abiTypesOnly)return true;
  // Annotate aliases before code generation reaches declarations using them.
  struct Aliases:RecursiveASTVisitor<Aliases> {
   Consumer &owner;explicit Aliases(Consumer &c):owner(c){}
   bool VisitTypedefNameDecl(TypedefNameDecl *alias) {owner.alignType(alias);return true;}
  } aliases(*this);
  for(auto *declaration:group)aliases.TraverseDecl(declaration);
  return true;
 }
 bool VisitVarDecl(VarDecl *variable) {
  if(definitionsOnly)return true;
  auto *array=dyn_cast_or_null<IncompleteArrayType>(
      compiler.getASTContext().getAsArrayType(variable->getType()));
  bool completeElement=array && !array->getElementType()->isIncompleteType();
  if(!variable->getDeclContext()->isFileContext() ||
     !variable->hasGlobalStorage() || !variable->hasExternalStorage() ||
     !variable->getIdentifier() || (variable->getType()->isIncompleteType() && !completeElement) ||
     variable->hasAttr<AnnotateAttr>() || variable->getDefinition())return true;
  if(seen.insert(variable->getCanonicalDecl()).second)variables.push_back(variable);
  return true;
 }
 // Callback operands and table initializers need the same declared source
 // prototype as direct calls. They may never occur as a CallExpr in this TU.
 bool VisitDeclRefExpr(DeclRefExpr *reference) {
  if(definitionsOnly)return true;
  auto *function=dyn_cast<FunctionDecl>(reference->getDecl());
  if(!usableFunction(function) ||
     !function->hasExternalFormalLinkage() || function->getDefinition())return true;
  if(seenFunctions.insert(function->getCanonicalDecl()).second)functions.push_back(function);
  return true;
 }
 bool VisitFunctionDecl(FunctionDecl *function) {
  if(!definitionsOnly || !usableFunction(function) ||
     !function->getDeclContext()->isFileContext() ||
     !function->doesThisDeclarationHaveABody() ||
     !selectedDefinitions.count(function->getNameAsString()))return true;
  if(seenFunctions.insert(function->getCanonicalDecl()).second)functions.push_back(function);
  return true;
 }
 void HandleTranslationUnit(ASTContext &context)override {
  if(abiTypesOnly && !definitionsOnly)return;
  TraverseDecl(context.getTranslationUnitDecl());
  for(auto *variable:variables) {
   auto location=variable->getLocation();
   auto type=context.getPointerType(variable->getType());
   auto *reference=DeclRefExpr::Create(context,{}, {},variable,false,location,
       variable->getType(),VK_LValue);
   auto *address=UnaryOperator::Create(context,reference,UO_AddrOf,type,VK_PRValue,
       OK_Ordinary,location,false,FPOptionsOverride());
   auto name="__ebpfos_source_decl_"+variable->getNameAsString();
   auto *witness=VarDecl::Create(context,context.getTranslationUnitDecl(),location,
       location,&context.Idents.get(name),type,context.getTrivialTypeSourceInfo(type),SC_Static);
   witness->setInit(address);witness->addAttr(UsedAttr::CreateImplicit(context));
   for(auto *attribute:variable->specific_attrs<BTFDeclTagAttr>())
    witness->addAttr(attribute->clone(context));
   context.getTranslationUnitDecl()->addDecl(witness);
   compiler.getASTConsumer().HandleTopLevelDecl(DeclGroupRef(witness));
  }
  for(auto *function:functions) {
   auto location=function->getLocation();
   auto type=context.getPointerType(function->getType());
   auto *reference=DeclRefExpr::Create(context,{}, {},function,false,location,
       function->getType(),VK_LValue);
   auto *address=UnaryOperator::Create(context,reference,UO_AddrOf,type,VK_PRValue,
       OK_Ordinary,location,false,FPOptionsOverride());
   auto name="__ebpfos_source_decl_"+function->getNameAsString();
   if(definitionsOnly) {
    // Retain the actual C function-pointer type, including aggregate returns
    // and used pointer parameters. Each TU keeps its own source declaration.
    llvm::MD5 digest;auto &manager=context.getSourceManager();
    digest.update(manager.getBufferName(manager.getLocForStartOfFile(manager.getMainFileID())));
    digest.update(llvm::StringRef("\0",1));digest.update(function->getName());
    llvm::MD5::MD5Result result;digest.final(result);llvm::SmallString<32> text;
    llvm::MD5::stringifyResult(result,text);
    name="__ebpfos_source_function_type_"+text.str().str();
   }
   auto witnessType=definitionsOnly?context.getConstType(type):type;
   auto *witness=VarDecl::Create(context,context.getTranslationUnitDecl(),location,
       location,&context.Idents.get(name),witnessType,
       context.getTrivialTypeSourceInfo(witnessType),SC_Static);
   witness->setInit(address);witness->addAttr(UsedAttr::CreateImplicit(context));
   context.getTranslationUnitDecl()->addDecl(witness);
   compiler.getASTConsumer().HandleTopLevelDecl(DeclGroupRef(witness));
  }
 }
};
class Action:public PluginASTAction {
 bool definitionsOnly=false,abiTypesOnly=false;
 std::set<std::string> selected;
 bool ParseArgs(const CompilerInstance &,const std::vector<std::string>&args)override {
  for(llvm::StringRef option:args) {
   if(option=="abi-types") {
    if(abiTypesOnly)return false;
    abiTypesOnly=true;continue;
   }
   if(definitionsOnly || !option.consume_front("defined-functions="))return false;
   std::ifstream file(option.str());std::string name;
   if(!file)return false;
   while(file>>name)selected.insert(name);
   definitionsOnly=true;
   if(!file.eof() || selected.empty())return false;
  }
  return true;
 }
 std::unique_ptr<ASTConsumer>CreateASTConsumer(CompilerInstance &compiler,llvm::StringRef)override {
  return std::make_unique<Consumer>(compiler,definitionsOnly,selected,abiTypesOnly);
 }
 ActionType getActionType()override{return CmdlineBeforeMainAction;}
};
}
static FrontendPluginRegistry::Add<Action> registration("ebpfos-source-declarations",
 "retain source extern declaration types without allocating objects");
