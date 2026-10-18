// SPDX-License-Identifier: GPL-2.0-only
// Preserve the actual C types of extern objects,which Clang omits from DWARF.
// The LLVM source pass consumes these compile-time witnesses before lowering.
#include "clang/AST/Attr.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include <set>
using namespace clang;
namespace {
class Consumer:public ASTConsumer,public RecursiveASTVisitor<Consumer> {
 CompilerInstance &compiler;
 std::set<VarDecl *> seen;
 std::vector<VarDecl *> variables;
public:
 explicit Consumer(CompilerInstance &c):compiler(c){}
 bool VisitVarDecl(VarDecl *variable) {
  if(!variable->getDeclContext()->isFileContext() ||
     !variable->hasGlobalStorage() || !variable->hasExternalStorage() ||
     !variable->getIdentifier() || variable->getType()->isIncompleteType() ||
     variable->hasAttr<AnnotateAttr>() || variable->getDefinition())return true;
  if(seen.insert(variable->getCanonicalDecl()).second)variables.push_back(variable);
  return true;
 }
 void HandleTranslationUnit(ASTContext &context)override {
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
 }
};
class Action:public PluginASTAction {
 bool ParseArgs(const CompilerInstance &,const std::vector<std::string>&args)override{return args.empty();}
 std::unique_ptr<ASTConsumer>CreateASTConsumer(CompilerInstance &compiler,llvm::StringRef)override {
  return std::make_unique<Consumer>(compiler);
 }
 ActionType getActionType()override{return CmdlineBeforeMainAction;}
};
}
static FrontendPluginRegistry::Add<Action> registration("ebpfos-source-declarations",
 "retain source extern object declaration types without allocating objects");
