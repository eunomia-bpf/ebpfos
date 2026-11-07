// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "clang/AST/Decl.h"
#include "clang/AST/Stmt.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Lex/MacroInfo.h"
namespace ebpfos::native_set {
class ConfiguredSource {
  clang::CompilerInstance &compiler;
public:
  explicit ConfiguredSource(clang::CompilerInstance &c):compiler(c){}
  std::string macroConfiguration(const clang::MacroInfo *macro)const {
    return macro->getDefinitionLoc().printToString(compiler.getSourceManager());
  }
  std::string body(clang::FunctionDecl *function,clang::Stmt *expansion=nullptr,llvm::StringRef macroName={}) {
    if(expansion)return macroName.str();
    auto *definition=function->getDefinition();
    if(!definition)return {};
    return definition->getLocation().printToString(compiler.getSourceManager())+":"+definition->getNameAsString();
  }
};
}
