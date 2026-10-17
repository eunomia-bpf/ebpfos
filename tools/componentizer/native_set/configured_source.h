// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/AST/RecordLayout.h"
#include "clang/Basic/TargetInfo.h"
#include "clang/Basic/Builtins.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Lex/Lexer.h"
#include "clang/Lex/PPCallbacks.h"
#include "clang/Lex/Preprocessor.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/Support/SHA256.h"
#include <map>
#include <set>
namespace ebpfos::native_set {
// Source identity alone misses conditional compilation in unchanged headers.
// Keep final expanded tokens, resolved expression semantics, kernel
// configuration and defined inline dependencies. These facts only restrict
// an existing source substitution; spelling does not determine C semantics.
class ConfiguredSource {
  clang::CompilerInstance &compiler;
  struct Spelling {unsigned offset;std::string value;};
  std::map<unsigned,std::vector<Spelling>> tokens;
  std::map<const clang::FunctionDecl *,std::string> bodies;
  std::set<const clang::FunctionDecl *> active;
  std::map<const clang::MacroInfo *,std::string> macroConfigurations;
  bool configDirty=true;
  std::string configuration;
  struct ConfigChanges:clang::PPCallbacks {
    ConfiguredSource &owner;
    ConfigChanges(ConfiguredSource &o):owner(o){}
    void changed(const clang::Token &token) {
      if(token.getIdentifierInfo() && token.getIdentifierInfo()->getName().starts_with("CONFIG_"))owner.configDirty=true;
    }
    void MacroDefined(const clang::Token &token,const clang::MacroDirective *directive)override {
      changed(token);auto *macro=directive->getMacroInfo();
      if(macro && macro->isFunctionLike() && !macro->isVariadic() && !macro->getNumParams())
        owner.macroConfigurations[macro]=owner.config();
    }
    void MacroUndefined(const clang::Token &token,const clang::MacroDefinition &,const clang::MacroDirective *)override{changed(token);}
  };
  static void add(llvm::SHA256 &hash,llvm::StringRef value) {
    hash.update(std::to_string(value.size()));hash.update(":");hash.update(value);
  }
  std::string config() {
    if(!configDirty)return configuration;
    auto &pp=compiler.getPreprocessor();std::map<std::string,std::string> selected;
    for(auto &entry:pp.macros()) {
      auto *identifier=entry.first;if(!identifier->getName().starts_with("CONFIG_"))continue;
      auto *macro=pp.getMacroDefinition(identifier).getMacroInfo();if(!macro)continue;
      std::string value;
      for(auto &token:macro->tokens()) {auto text=pp.getSpelling(token);value+=std::to_string(text.size())+":"+text;}
      selected.emplace(identifier->getName().str(),std::move(value));
    }
    llvm::SHA256 hash;add(hash,compiler.getTarget().getTriple().str());
    auto &language=compiler.getLangOpts();
    add(hash,std::to_string(language.CharIsSigned)+":"+std::to_string(language.ShortEnums)+":"+
        std::to_string(language.GNUMode)+":"+std::to_string(language.MSBitfields));
    for(auto &[name,value]:selected){add(hash,name);add(hash,value);}
    configuration=llvm::toHex(hash.final(),true);configDirty=false;return configuration;
  }
public:
  explicit ConfiguredSource(clang::CompilerInstance &c):compiler(c) {
    auto &pp=compiler.getPreprocessor();pp.addPPCallbacks(std::make_unique<ConfigChanges>(*this));
    pp.setTokenWatcher([this](const clang::Token &token) {
      if(token.isAnnotation() || token.is(clang::tok::eof) || token.getLocation().isInvalid())return;
      auto &sm=compiler.getSourceManager();auto where=sm.getExpansionLoc(token.getLocation());
      if(where.isInvalid() || !where.isFileID())return;
      tokens[sm.getFileID(where).getHashValue()].push_back({sm.getFileOffset(where),compiler.getPreprocessor().getSpelling(token)});
    });
  }
  std::string macroConfiguration(const clang::MacroInfo *macro)const {
    auto found=macroConfigurations.find(macro);return found==macroConfigurations.end()?std::string():found->second;
  }
  std::string body(clang::FunctionDecl *function,clang::Stmt *expansion=nullptr,llvm::StringRef macroConfig={}) {
    if(expansion && macroConfig.empty())return {};
    auto *definition=function->getDefinition();if(!definition)return {};
    if(!expansion)if(auto found=bodies.find(definition);found!=bodies.end())return found->second;
    if(!active.insert(definition).second)return {};
    auto &sm=compiler.getSourceManager();auto *statement=expansion?expansion:definition->getBody();
    auto begin=sm.getExpansionLoc(expansion?statement->getBeginLoc():definition->getBeginLoc()),end=sm.getExpansionLoc(expansion?statement->getEndLoc():definition->getEndLoc());
    std::string result;
    if(begin.isValid() && end.isValid() && sm.getFileID(begin)==sm.getFileID(end)) {
      llvm::SHA256 hash;add(hash,expansion?"configured-macro-v1":"configured-source-v2");add(hash,expansion?macroConfig:llvm::StringRef(config()));
      unsigned first=sm.getFileOffset(begin),last=sm.getFileOffset(end),count=0;
      for(auto &token:tokens[sm.getFileID(begin).getHashValue()])if(token.offset>=first && token.offset<=last){add(hash,token.value);++count;}
      struct Dependencies:clang::RecursiveASTVisitor<Dependencies> {
        clang::ASTContext &context;
        llvm::SHA256 &hash;
        std::set<clang::FunctionDecl *> calls;
        std::set<const clang::Expr *> direct;
        std::set<const clang::VarDecl *> locals;
        bool macro;
        bool indirect=false;
        Dependencies(clang::ASTContext &c,llvm::SHA256 &h,bool m):context(c),hash(h),macro(m){}
        bool VisitReturnStmt(clang::ReturnStmt *) {if(macro)indirect=true;return true;}
        bool VisitGotoStmt(clang::GotoStmt *) {if(macro)indirect=true;return true;}
        bool VisitIndirectGotoStmt(clang::IndirectGotoStmt *) {if(macro)indirect=true;return true;}
        bool VisitAddrLabelExpr(clang::AddrLabelExpr *) {if(macro)indirect=true;return true;}
        bool VisitBreakStmt(clang::BreakStmt *) {if(macro)indirect=true;return true;}
        bool VisitContinueStmt(clang::ContinueStmt *) {if(macro)indirect=true;return true;}
        bool VisitPredefinedExpr(clang::PredefinedExpr *) {if(macro)indirect=true;return true;}
        bool VisitGCCAsmStmt(clang::GCCAsmStmt *statement) {if(macro && statement->isAsmGoto())indirect=true;return true;}
        // Static assertions have no runtime expression; Clang can leave the
        // diagnostic string without a type while handling a top-level group.
        bool TraverseStaticAssertDecl(clang::StaticAssertDecl *) {return true;}
        void integer(const llvm::APSInt &value) {
          llvm::SmallString<32> text;value.toString(text,10);
          add(hash,std::to_string(value.getBitWidth()));add(hash,value.isUnsigned()?"unsigned":"signed");add(hash,text);
        }
        bool VisitExpr(clang::Expr *expression) {
          if(expression->getType().isNull()) {indirect=true;return true;}
          auto type=expression->getType().getCanonicalType();
          add(hash,expression->getStmtClassName());add(hash,type.getAsString());
          if(type->isDependentType() || type->isVariablyModifiedType()) {indirect=true;return true;}
          // A reference to __builtin_add_overflow has Clang's BuiltinFn
          // placeholder type, which has no target object layout.
          if(!type->isPlaceholderType() && !type->isIncompleteType() && !type->isFunctionType() && !type->isVoidType()) {
            auto info=context.getTypeInfo(type);
            add(hash,std::to_string(info.Width));add(hash,std::to_string(info.Align));
          }
          // These expressions refer to declarations outside the captured
          // function tokens. Hash their resolved values, including typedef
          // size/alignment and record offsetof, rather than their spelling.
          if(llvm::isa<clang::UnaryExprOrTypeTraitExpr>(expression) ||
              llvm::isa<clang::OffsetOfExpr>(expression) ||
              llvm::isa<clang::TypeTraitExpr>(expression)) {
            clang::Expr::EvalResult value;
            if(expression->EvaluateAsInt(value,context) && !value.HasSideEffects && !value.HasUndefinedBehavior)
              integer(value.Val.getInt());
            else indirect=true;
          }
          return true;
        }
        bool VisitMemberExpr(clang::MemberExpr *expression) {
          auto *field=llvm::dyn_cast<clang::FieldDecl>(expression->getMemberDecl());
          if(!field || !field->getParent()->isCompleteDefinition()) {indirect=true;return true;}
          auto &layout=context.getASTRecordLayout(field->getParent());
          add(hash,field->getName());add(hash,std::to_string(layout.getFieldOffset(field->getFieldIndex())));
          add(hash,std::to_string(layout.getSize().getQuantity()));add(hash,std::to_string(layout.getAlignment().getQuantity()));
          if(field->isBitField())add(hash,std::to_string(field->getBitWidthValue(context)));
          return true;
        }
        bool VisitCallExpr(clang::CallExpr *call) {
          auto *callee=call->getDirectCallee();if(!callee){indirect=true;return true;}
          // An inline dependency can observe its eventual caller's frame too.
          // Apply this restriction to every cached function body, so neither
          // function nor macro forwarding can hide it one call edge deeper.
          if(callee->getBuiltinID() && !context.BuiltinInfo.isConst(callee->getBuiltinID()))indirect=true;
          direct.insert(call->getCallee()->IgnoreParenImpCasts());
          if(callee->getStorageClass()==clang::SC_Static || callee->isInlineSpecified())calls.insert(callee->getCanonicalDecl());
          return true;
        }
        bool VisitVarDecl(clang::VarDecl *variable) {
          locals.insert(variable);
          if(variable->isStaticLocal())indirect=true;
          return true;
        }
        bool VisitDeclRefExpr(clang::DeclRefExpr *reference) {
          if(auto *constant=llvm::dyn_cast<clang::EnumConstantDecl>(reference->getDecl()))integer(constant->getInitVal());
          if(auto *variable=llvm::dyn_cast<clang::VarDecl>(reference->getDecl())) {
            if(variable->isStaticLocal() || (!variable->hasLocalStorage() && variable->getFormalLinkage()==clang::Linkage::Internal))indirect=true;
            // A different translation unit can expose a constant initializer
            // to this compiler which was unavailable to the native wrapper.
            // Tokens and types alone do not bind that external source state.
            if(!variable->hasLocalStorage() && variable->getType().isConstQualified())indirect=true;
            if(macro && variable->hasLocalStorage() && !locals.count(variable))indirect=true;
          }
          if(llvm::isa<clang::FunctionDecl>(reference->getDecl()) && !direct.count(reference))indirect=true;
          return true;
        }
      } dependencies(compiler.getASTContext(),hash,expansion!=nullptr);
      dependencies.TraverseStmt(statement);
      std::map<std::string,std::string> digests;bool complete=count && !dependencies.indirect;
      for(auto *callee:dependencies.calls) {
        auto digest=body(callee);if(digest.empty()){complete=false;break;}
        digests.emplace(callee->getNameAsString(),std::move(digest));
      }
      for(auto &[name,digest]:digests){add(hash,name);add(hash,digest);}
      if(complete)result=llvm::toHex(hash.final(),true);
    }
    active.erase(definition);if(!expansion)bodies.emplace(definition,result);return result;
  }
  void remember(clang::DeclGroupRef declarations) {
    struct Definitions:clang::RecursiveASTVisitor<Definitions> {
      ConfiguredSource &source;
      Definitions(ConfiguredSource &s):source(s){}
      bool VisitFunctionDecl(clang::FunctionDecl *f){if(f->doesThisDeclarationHaveABody())source.body(f);return true;}
    } definitions(*this);
    for(auto *declaration:declarations)definitions.TraverseDecl(declaration);
  }
};
} // namespace ebpfos::native_set
