// SPDX-License-Identifier: GPL-2.0-only
// Source footprint only: effects belong to tools/componentizer/effects.
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "clang/Lex/MacroInfo.h"
#include "clang/Lex/PPCallbacks.h"
#include "clang/Lex/Preprocessor.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <set>
#include <vector>
#include <memory>
using namespace clang;
namespace {
struct MacroUse {std::string name;unsigned begin,end,expansion;};
class Macros : public PPCallbacks {
  SourceManager &source;
  std::shared_ptr<std::vector<MacroUse>> uses;
public:
  Macros(SourceManager &s,std::shared_ptr<std::vector<MacroUse>> u):source(s),uses(std::move(u)){}
  void MacroExpands(const Token &token,const MacroDefinition &definition,
                    SourceRange range,const MacroArgs *) override {
    auto *info=definition.getMacroInfo();if(!info)return;
    auto begin=source.getSpellingLoc(info->getDefinitionLoc());
    auto end=source.getSpellingLoc(info->getDefinitionEndLoc());
    auto expansion=source.getExpansionLoc(range.getBegin());
    if(begin.isInvalid()||end.isInvalid()||expansion.isInvalid()||
       !source.isWrittenInMainFile(begin)||!source.isWrittenInMainFile(end)||
       !source.isWrittenInMainFile(expansion))return;
    uses->push_back({token.getIdentifierInfo()->getName().str(),source.getSpellingLineNumber(begin),
      source.getSpellingLineNumber(end),source.getSpellingLineNumber(expansion)});
  }
};
class Consumer : public ASTConsumer, public RecursiveASTVisitor<Consumer> {
  CompilerInstance &compiler;
  std::shared_ptr<std::vector<MacroUse>> uses;
  llvm::json::Array functions;
  std::set<const FunctionDecl *> seen;
public:
  Consumer(CompilerInstance &c,std::shared_ptr<std::vector<MacroUse>> u) : compiler(c),uses(std::move(u)) {}
  bool VisitFunctionDecl(FunctionDecl *function) {
    if (!function->doesThisDeclarationHaveABody() ||
        !seen.insert(function->getCanonicalDecl()).second) return true;
    auto &sm = compiler.getSourceManager();
    auto begin = sm.getExpansionLoc(function->getBeginLoc());
    auto end = sm.getExpansionRange(function->getEndLoc()).getEnd();
    end = sm.getExpansionLoc(end);
    if (begin.isInvalid() || end.isInvalid() ||
        !sm.isWrittenInMainFile(begin) || !sm.isWrittenInMainFile(end)) return true;
    functions.push_back(llvm::json::Object{
        {"function", function->getNameAsString()},
        {"begin", (int64_t)sm.getSpellingLineNumber(begin)},
        {"end", (int64_t)sm.getSpellingLineNumber(end)}});
    return true;
  }
  void HandleTranslationUnit(ASTContext &context) override {
    TraverseDecl(context.getTranslationUnitDecl());
    const char *path = std::getenv("EBPFOS_FUNCTION_SPANS");
    if (!path) return;
    std::error_code error;
    llvm::raw_fd_ostream output(path, error);
    if (error) { llvm::errs() << "function spans: " << error.message() << '\n'; return; }
    llvm::json::Array macros;
    for(auto &use:*uses)macros.push_back(llvm::json::Object{{"macro",use.name},
      {"definition_begin",int64_t(use.begin)},{"definition_end",int64_t(use.end)},
      {"expansion",int64_t(use.expansion)}});
    output << llvm::json::Value(llvm::json::Object{
        {"parse_errors", compiler.getDiagnostics().hasErrorOccurred()},
        {"functions", std::move(functions)},{"main_file_macro_uses",std::move(macros)}}) << '\n';
  }
};
class Action : public PluginASTAction {
  bool ParseArgs(const CompilerInstance &, const std::vector<std::string> &) override { return true; }
  std::unique_ptr<ASTConsumer> CreateASTConsumer(CompilerInstance &compiler, llvm::StringRef) override {
    auto uses=std::make_shared<std::vector<MacroUse>>();
    compiler.getPreprocessor().addPPCallbacks(std::make_unique<Macros>(compiler.getSourceManager(),uses));
    return std::make_unique<Consumer>(compiler,uses);
  }
  ActionType getActionType() override { return CmdlineBeforeMainAction; }
};
}
static FrontendPluginRegistry::Add<Action> registration(
    "ebpfos-function-spans", "record configured source function spans without changing the program");
