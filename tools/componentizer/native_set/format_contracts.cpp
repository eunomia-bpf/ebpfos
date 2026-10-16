// SPDX-License-Identifier: GPL-2.0-only
// Read Clang's semantic printf annotations from configured Linux declarations.
#include "clang/AST/Attr.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/FileSystem.h"
#include <map>
#include <set>
using namespace clang;
namespace {
class Consumer : public ASTConsumer, public RecursiveASTVisitor<Consumer> {
  std::string output;
  std::map<std::string,std::set<std::pair<int,int>>> functions;
public:
  explicit Consumer(std::string output):output(std::move(output)) {}
  bool VisitFunctionDecl(FunctionDecl *function) {
    if(!function->getIdentifier() || function->getFormalLinkage()!=Linkage::External ||
       function->isCXXClassMember())return true;
    for(auto *attribute:function->specific_attrs<FormatAttr>())
      if(attribute->getType()->getName()=="printf" && attribute->getFormatIdx()>0 &&
         unsigned(attribute->getFormatIdx())<=function->getNumParams())
        functions[function->getNameAsString()].insert({attribute->getFormatIdx()-1,attribute->getFirstArg()});
    return true;
  }
  void HandleTranslationUnit(ASTContext &context) override {
    TraverseDecl(context.getTranslationUnitDecl());
    llvm::json::Array rows;
    for(auto &[name,formats]:functions) {
      llvm::json::Array annotations;
      for(auto [index,first]:formats)annotations.push_back(llvm::json::Object{{"index",index},{"first",first}});
      rows.push_back(llvm::json::Object{{"function",name},{"printf",std::move(annotations)}});
    }
    std::error_code error;llvm::raw_fd_ostream stream(output,error);
    if(error)llvm::report_fatal_error("cannot write printf contracts");
    stream<<llvm::formatv("{0:2}\n",llvm::json::Value(std::move(rows)));
  }
};
class Action : public PluginASTAction {
  std::string output;
  bool ParseArgs(const CompilerInstance &,const std::vector<std::string> &args) override {
    if(args.size()!=1)return false;output=args[0];return true;
  }
  std::unique_ptr<ASTConsumer> CreateASTConsumer(CompilerInstance &,llvm::StringRef) override {
    return std::make_unique<Consumer>(output);
  }
};
FrontendPluginRegistry::Add<Action> registration("ebpfos-format-contracts","read configured printf contracts");
}
