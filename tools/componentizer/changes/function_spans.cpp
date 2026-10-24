// SPDX-License-Identifier: GPL-2.0-only
// Source footprint only: effects belong to tools/componentizer/effects.
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <set>
using namespace clang;
namespace {
class Consumer : public ASTConsumer, public RecursiveASTVisitor<Consumer> {
  CompilerInstance &compiler;
  llvm::json::Array functions;
  std::set<const FunctionDecl *> seen;
public:
  explicit Consumer(CompilerInstance &c) : compiler(c) {}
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
    output << llvm::json::Value(llvm::json::Object{
        {"parse_errors", compiler.getDiagnostics().hasErrorOccurred()},
        {"functions", std::move(functions)}}) << '\n';
  }
};
class Action : public PluginASTAction {
  bool ParseArgs(const CompilerInstance &, const std::vector<std::string> &) override { return true; }
  std::unique_ptr<ASTConsumer> CreateASTConsumer(CompilerInstance &compiler, llvm::StringRef) override {
    return std::make_unique<Consumer>(compiler);
  }
  ActionType getActionType() override { return CmdlineBeforeMainAction; }
};
}
static FrontendPluginRegistry::Add<Action> registration(
    "ebpfos-function-spans", "record configured source function spans without changing the program");
