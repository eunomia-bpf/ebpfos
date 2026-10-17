// SPDX-License-Identifier: GPL-2.0-only
// Harvest positive source effects even when configured diagnostic macros are
// compiled out. This plugin changes no Linux declaration or executable body.
#include "configured_source.h"
#include "clang/AST/Attr.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "clang/Lex/PPCallbacks.h"
#include "clang/Lex/MacroArgs.h"
#include "clang/Lex/Lexer.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MD5.h"
#include "llvm/Support/MemoryBuffer.h"
#include <cstdlib>
#include <map>
#include <set>
using namespace clang;
namespace {
struct Event {SourceLocation location;std::string macro,effect;};
struct State {std::vector<Event> events;std::string output;};
class Macros:public PPCallbacks {
  std::shared_ptr<State> state;
  CompilerInstance &compiler;
public:
  Macros(std::shared_ptr<State> s,CompilerInstance &c):state(std::move(s)),compiler(c){}
  void MacroExpands(const Token &token,const MacroDefinition &,SourceRange,
                    const MacroArgs *arguments) override {
    if(!token.getIdentifierInfo())return;
    llvm::StringRef name=token.getIdentifierInfo()->getName(),effect;
    if(name=="might_sleep" || name=="might_fault")effect="may_sleep";
    else if(name=="might_sleep_if")effect="conditional_may_sleep";
    else if(name=="lockdep_assert_in_rcu_read_lock" ||
            name=="lockdep_assert_in_rcu_reader")effect="requires_rcu";
    else if(name=="RCU_LOCKDEP_WARN" && arguments) {
      // Only the exact source precondition !rcu_read_lock_held() is
      // unconditional. Compound predicates can permit another lock, or
      // depend on an argument; they do not establish this contract.
      auto *tokens=arguments->getUnexpArgument(0);
      unsigned length=MacroArgs::getArgLength(tokens),begin=0,end=length;
      while(end>begin+1 && tokens[begin].is(tok::l_paren) &&
            tokens[end-1].is(tok::r_paren)) {
        unsigned depth=0;bool whole=true;
        for(unsigned i=begin;i<end-1;++i) {
          if(tokens[i].is(tok::l_paren))++depth;
          else if(tokens[i].is(tok::r_paren))--depth;
          if(!depth){whole=false;break;}
        }
        if(!whole)break;
        ++begin;--end;
      }
      bool exact=end-begin==4 && tokens[begin].is(tok::exclaim) &&
          tokens[begin+1].getIdentifierInfo() &&
          tokens[begin+1].getIdentifierInfo()->getName()=="rcu_read_lock_held" &&
          tokens[begin+2].is(tok::l_paren) && tokens[begin+3].is(tok::r_paren);
      effect=exact?"requires_rcu":"conditional_rcu_obligation";
    }
    else if(name=="lockdep_assert_held" || name=="lockdep_assert_held_read" ||
            name=="lockdep_assert_held_write")effect="requires_lock";
    else if(name=="lockdep_assert_irqs_disabled")effect="requires_irqs_disabled";
    else if(name=="lockdep_assert_preemption_disabled")effect="requires_preemption_disabled";
    // A nested diagnostic inherits its enclosing conditional macro. Do not
    // turn GFP-dependent sleepability into an unconditional requirement.
    if(effect=="may_sleep" && token.getLocation().isMacroID())effect="conditional_may_sleep";
    if(!effect.empty())state->events.push_back({token.getLocation(),name.str(),effect.str()});
  }
};
class Consumer:public ASTConsumer,public RecursiveASTVisitor<Consumer> {
  std::shared_ptr<State> state;CompilerInstance &compiler;llvm::json::Array functions;
  std::set<std::string> calls;
  std::vector<Event> markers;
  std::map<unsigned,std::string> fileHashes;
  ebpfos::native_set::ConfiguredSource configured;
  std::set<std::string> configuredNames;
  static std::string symbol(FunctionDecl *f) {
    if(auto *label=f->getAttr<AsmLabelAttr>())return label->getLabel().str();
    return f->getNameAsString();
  }
  std::string digest(SourceLocation location) {
    auto &sm=compiler.getSourceManager();auto file=sm.getFileID(sm.getExpansionLoc(location));
    auto &value=fileHashes[file.getHashValue()];
    if(value.empty()) {
      llvm::MD5 hash;hash.update(sm.getBufferData(file));llvm::MD5::MD5Result result;hash.final(result);
      llvm::SmallString<32> text;llvm::MD5::stringifyResult(result,text);value=text.str().str();
    }
    return value;
  }
  // The stock wrapper and source primitive have identical C interfaces.
  // Initially support the complete void/no-argument scope family only;
  // casts, arguments, additional statements and external callees defer.
  llvm::json::Value forwardingScope(FunctionDecl *wrapper) {
    auto *body=dyn_cast<CompoundStmt>(wrapper->getBody());
    if(!wrapper->getReturnType()->isVoidType() || wrapper->getNumParams() ||
        wrapper->isVariadic() || !body || body->size()!=1)return nullptr;
    auto *call=dyn_cast<CallExpr>(*body->body_begin());
    auto *callee=call ? call->getDirectCallee():nullptr;
    if(!callee || callee->getCanonicalDecl()==wrapper->getCanonicalDecl() ||
        callee->getStorageClass()!=SC_Static || !callee->hasBody() ||
        !callee->isInlineSpecified() || callee->isVariadic() ||
        callee->getNumParams() || call->getNumArgs() ||
        !compiler.getASTContext().hasSameType(wrapper->getType(),callee->getType()))return nullptr;
    auto &sm=compiler.getSourceManager();auto where=sm.getExpansionLoc(callee->getLocation());
    return llvm::json::Object{{"function",symbol(callee)},{"file",sm.getFilename(where).str()},
      {"line",sm.getSpellingLineNumber(where)},{"source_md5",digest(where)},
      {"configured_body_sha256",configured.body(callee)}};
  }
public:
  Consumer(std::shared_ptr<State> s,CompilerInstance &c):state(std::move(s)),compiler(c),configured(c) {
    if(const char *path=std::getenv("EBPFOS_STOCK_SOURCE_SCOPES")) {
      auto bytes=llvm::MemoryBuffer::getFile(path);if(!bytes)llvm::report_fatal_error("missing stock source scopes");
      auto parsed=llvm::json::parse((*bytes)->getBuffer());auto *object=parsed?parsed->getAsObject():nullptr;
      auto *aliases=object?object->getArray("aliases"):nullptr;if(!aliases)llvm::report_fatal_error("invalid stock source scopes");
      for(auto &value:*aliases)if(auto *row=value.getAsObject())if(auto name=row->getString("source_function"))configuredNames.insert(name->str());
    }
  }
  bool HandleTopLevelDecl(DeclGroupRef declarations)override {
    configured.remember(declarations);
    struct Identities:RecursiveASTVisitor<Identities> {
      Consumer &owner;Identities(Consumer &o):owner(o){}
      bool VisitFunctionDecl(FunctionDecl *function) {
        if(!function->doesThisDeclarationHaveABody() || !owner.configuredNames.count(function->getNameAsString()))return true;
        auto digest=owner.configured.body(function);if(!digest.empty())function->addAttr(BTFDeclTagAttr::CreateImplicit(
            function->getASTContext(),"ebpfos.source.body.sha256:"+digest));
        return true;
      }
    } identities(*this);
    for(auto *declaration:declarations)identities.TraverseDecl(declaration);
    return true;
  }
  bool VisitCallExpr(CallExpr *call) {
    if(auto *callee=call->getDirectCallee()) {
      calls.insert(symbol(callee));
      // Linux uses an empty inline function for might_fault when its debug
      // configuration is off. It still declares the caller's context duty.
      if(callee->getName()=="might_fault" && !callee->getNumParams() &&
          callee->getReturnType()->isVoidType())
        markers.push_back({call->getExprLoc(),"might_fault","may_sleep"});
    }
    return true;
  }
  bool TraverseFunctionDecl(FunctionDecl *f) {
    if(!f->doesThisDeclarationHaveABody() || !f->getIdentifier())return true;
    auto &sm=compiler.getSourceManager();auto *body=f->getBody();
    auto begin=sm.getExpansionLoc(body->getBeginLoc()),end=sm.getExpansionLoc(body->getEndLoc());
    if(begin.isInvalid() || end.isInvalid() || sm.getFileID(begin)!=sm.getFileID(end))return true;
    calls.clear();markers.clear();RecursiveASTVisitor<Consumer>::TraverseStmt(body);
    llvm::json::Array edges,effects,annotations;
    for(auto &name:calls)edges.push_back(name);
    for(auto &event:state->events) {
      auto location=sm.getExpansionLoc(event.location);
      if(location.isInvalid() || sm.getFileID(location)!=sm.getFileID(begin) ||
          sm.getFileOffset(location)<sm.getFileOffset(begin) || sm.getFileOffset(location)>sm.getFileOffset(end))continue;
      effects.push_back(llvm::json::Object{{"effect",event.effect},{"macro",event.macro},
          {"file",sm.getFilename(location).str()},{"line",sm.getSpellingLineNumber(location)}});
    }
    for(auto &event:markers) {
      auto location=sm.getExpansionLoc(event.location);
      effects.push_back(llvm::json::Object{{"effect",event.effect},{"macro",event.macro},
          {"file",sm.getFilename(location).str()},{"line",sm.getSpellingLineNumber(location)}});
    }
    for(auto *tag:f->specific_attrs<BTFDeclTagAttr>())annotations.push_back(tag->getBTFDeclTag().str());
    auto location=sm.getExpansionLoc(f->getLocation());
    functions.push_back(llvm::json::Object{{"function",symbol(f)},{"source_name",f->getNameAsString()},
        {"file",sm.getFilename(location).str()},{"line",sm.getSpellingLineNumber(location)},
        {"source_md5",digest(location)},{"forwarding_scope",forwardingScope(f)},
        {"calls",std::move(edges)},{"effects",std::move(effects)},{"annotations",std::move(annotations)}});
    return true;
  }
  void HandleTranslationUnit(ASTContext &context)override {
    if(state->output.empty())return;
    TraverseDecl(context.getTranslationUnitDecl());std::error_code error;
    llvm::raw_fd_ostream out(state->output,error);if(error)llvm::report_fatal_error("cannot write source context effects");
    out<<llvm::json::Value(std::move(functions))<<'\n';
  }
};
class Action:public PluginASTAction {
  std::shared_ptr<State> state=std::make_shared<State>();
  bool ParseArgs(const CompilerInstance &,const std::vector<std::string>&args)override {
    if(args.size()>1)return false;if(!args.empty())state->output=args[0];return true;
  }
  std::unique_ptr<ASTConsumer>CreateASTConsumer(CompilerInstance &compiler,llvm::StringRef)override {
    compiler.getPreprocessor().addPPCallbacks(std::make_unique<Macros>(state,compiler));
    return std::make_unique<Consumer>(state,compiler);
  }
  ActionType getActionType()override{return CmdlineBeforeMainAction;}
};
}
static FrontendPluginRegistry::Add<Action> registration("ebpfos-source-context-effects","retain Linux source context obligations");
