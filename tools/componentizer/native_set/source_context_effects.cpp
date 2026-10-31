// SPDX-License-Identifier: GPL-2.0-only
// Harvest positive source effects even when diagnostics are compiled out.
// Selected exact macro scopes retain their original bodies until the LLVM
// importer can bind an existing stock operation; unselected builds stay intact.
#include "configured_source.h"
#include "source_rcu_calls.h"
#include "derived_source_effects.h"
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
struct Event {SourceLocation location;std::string macro,effect;SourceRange argument;bool shared=false;};
struct MacroScope {std::string name;SourceLocation use,definition;const MacroInfo *info;};
struct State {std::vector<Event> events;std::vector<MacroScope> macros;std::string output;};
class Macros:public PPCallbacks {
  std::shared_ptr<State> state;
  CompilerInstance &compiler;
public:
  Macros(std::shared_ptr<State> s,CompilerInstance &c):state(std::move(s)),compiler(c){}
  void MacroExpands(const Token &token,const MacroDefinition &definition,SourceRange,
                    const MacroArgs *arguments) override {
    if(!token.getIdentifierInfo())return;
    llvm::StringRef name=token.getIdentifierInfo()->getName(),effect;
    auto *macro=definition.getMacroInfo();
    if(token.getLocation().isFileID() && macro && macro->isFunctionLike() &&
        !macro->isVariadic() && !macro->getNumParams())
      state->macros.push_back({name.str(),token.getLocation(),macro->getDefinitionLoc(),macro});
    if(name=="__assume_ctx_lock" || name=="__assume_shared_ctx_lock" ||
        name=="lockdep_assert_held" || name=="lockdep_assert_held_read" ||
        name=="lockdep_assert_held_write" || name=="lockdep_assert_held_once" ||
        name=="lockdep_assert_not_held") {
      bool excluded=name=="lockdep_assert_not_held";
      bool shared=name=="__assume_shared_ctx_lock" || name=="lockdep_assert_held_read";
      Event event{token.getLocation(),name.str(),excluded?"excludes_resource":"requires_resource",{},shared};
      if(arguments && macro && macro->getNumParams()==1) {
        auto *tokens=arguments->getUnexpArgument(0);auto length=MacroArgs::getArgLength(tokens);
        if(length)event.argument=SourceRange(tokens[0].getLocation(),tokens[length-1].getLocation());
      }
      state->events.push_back(std::move(event));return;
    }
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
    else if(name=="lockdep_assert_irqs_disabled")effect="requires_irqs_disabled";
    else if(name=="lockdep_assert_irqs_enabled")effect="requires_irqs_enabled";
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
  struct MacroAlias {std::string source,target,digest,body;unsigned line;};
  std::vector<MacroAlias> macroAliases;
  std::vector<MacroAlias> rcuAliases;
  std::map<const FunctionDecl *,int> rcuEffects;
  ebpfos::native_set::SourceRcuPreservation rcuPreservation;
  unsigned macroIndex=0;
  int rcuEffect(const FunctionDecl *callee) {
    auto *definition=callee->getDefinition();if(!definition)return 0;
    auto [found,inserted]=rcuEffects.emplace(definition,0);
    if(!inserted)return found->second;
    if(!definition->isInlineSpecified() || definition->getStorageClass()!=SC_Static ||
        definition->getNumParams() || definition->isVariadic() ||
        !definition->getReturnType()->isVoidType())return 0;
    auto &sm=compiler.getSourceManager();auto where=sm.getExpansionLoc(definition->getLocation());
    for(auto &alias:rcuAliases)if(alias.source==definition->getName() &&
        alias.line==sm.getSpellingLineNumber(where) && alias.digest==digest(where) &&
        alias.body==configured.body(const_cast<FunctionDecl *>(definition))) {
      int effect=alias.target=="bpf_rcu_read_lock"?1:-1;
      if(found->second && found->second!=effect){found->second=0;return 0;}
      found->second=effect;
    }
    return found->second;
  }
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
  const MacroScope *macroScope(Stmt *statement) {
    if(!isa<DoStmt>(statement) && !isa<CompoundStmt>(statement) && !isa<GCCAsmStmt>(statement))return nullptr;
    auto &sm=compiler.getSourceManager();
    if(!statement->getBeginLoc().isMacroID() || !statement->getEndLoc().isMacroID())return nullptr;
    auto begin=sm.getExpansionLoc(statement->getBeginLoc()),end=sm.getExpansionLoc(statement->getEndLoc());
    if(begin!=end)return nullptr;
    for(auto &macro:state->macros)if(macro.use==begin)return &macro;
    return nullptr;
  }
  llvm::json::Value forwardingMacro(FunctionDecl *wrapper) {
    auto *body=dyn_cast<CompoundStmt>(wrapper->getBody());
    if(!wrapper->getReturnType()->isVoidType() || wrapper->getNumParams() ||
        wrapper->isVariadic() || !body || body->size()!=1)return nullptr;
    auto *statement=*body->body_begin();auto *macro=macroScope(statement);if(!macro)return nullptr;
    auto identity=configured.body(wrapper,statement,configured.macroConfiguration(macro->info));if(identity.empty())return nullptr;
    auto &sm=compiler.getSourceManager();auto where=sm.getSpellingLoc(macro->definition);
    return llvm::json::Object{{"kind","macro"},{"function",macro->name},{"file",sm.getFilename(where).str()},
      {"line",sm.getSpellingLineNumber(where)},{"source_md5",digest(where)},{"configured_body_sha256",identity}};
  }
  void retainMacros(FunctionDecl *owner,Stmt *&statement) {
    if(!statement)return;
    if(auto *macro=macroScope(statement)) {
      for(auto &alias:macroAliases) {
        auto &sm=compiler.getSourceManager();auto where=sm.getSpellingLoc(macro->definition);
        if(alias.source!=macro->name || alias.line!=sm.getSpellingLineNumber(where) || alias.digest!=digest(where))continue;
        auto identity=configured.body(owner,statement,configured.macroConfiguration(macro->info));
        if(alias.body!=identity) {
          llvm::errs()<<"stock-source-macro: defer "<<alias.source<<" in "<<owner->getName()<<" configured="<<identity<<'\n';
          continue;
        }
        auto &context=compiler.getASTContext();auto *unit=context.getTranslationUnitDecl();
        std::string name;
        do{name="__ebpfos_source_macro_scope_"+std::to_string(macroIndex++);}
        while(!unit->lookup(DeclarationName(&context.Idents.get(name))).empty());
        auto type=context.getFunctionType(context.VoidTy,{},FunctionProtoType::ExtProtoInfo());
        auto location=statement->getBeginLoc();
        auto *function=FunctionDecl::Create(context,unit,location,location,&context.Idents.get(name),type,
          context.getTrivialTypeSourceInfo(type),SC_Static,false,true,true,ConstexprSpecKind::Unspecified);
        // Retain the actual expansion in an inline C function. The LLVM
        // importer can still leave it intact if the stock target is defined,
        // incompatible or otherwise unavailable in this translation unit.
        struct Locals:RecursiveASTVisitor<Locals> {
          FunctionDecl *owner;Locals(FunctionDecl *f):owner(f){}
          bool VisitVarDecl(VarDecl *variable){if(variable->hasLocalStorage())variable->setDeclContext(owner);return true;}
        } locals(function);locals.TraverseStmt(statement);
        function->setBody(CompoundStmt::Create(context,{statement},FPOptionsOverride(),location,statement->getEndLoc()));
        function->addAttr(AlwaysInlineAttr::CreateImplicit(context));
        function->addAttr(BTFDeclTagAttr::CreateImplicit(context,"ebpfos.source.macro:"+alias.source+":"+alias.digest+":"+std::to_string(alias.line)));
        function->addAttr(BTFDeclTagAttr::CreateImplicit(context,"ebpfos.source.body.sha256:"+alias.body));
        unit->addDecl(function);
        // Adding an AST declaration alone does not notify Clang's codegen
        // consumer: it otherwise emits an unresolved external declaration.
        compiler.getASTConsumer().HandleTopLevelDecl(DeclGroupRef(function));
        llvm::errs()<<"stock-source-macro: retain "<<alias.source<<" in "<<owner->getName()<<'\n';
        auto *reference=DeclRefExpr::Create(context,NestedNameSpecifierLoc(),SourceLocation(),function,false,location,type,VK_LValue);
        auto *pointer=ImplicitCastExpr::Create(context,context.getPointerType(type),CK_FunctionToPointerDecay,reference,nullptr,VK_PRValue,FPOptionsOverride());
        statement=CallExpr::Create(context,pointer,{},context.VoidTy,VK_PRValue,location,FPOptionsOverride());
        return;
      }
      // Never substitute an interior fragment of an unmatched macro scope.
      return;
    }
    for(auto child=statement->child_begin();child!=statement->child_end();++child)retainMacros(owner,*child);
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
        !compiler.getASTContext().hasSameType(wrapper->getType(),callee->getType()))return forwardingMacro(wrapper);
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
      for(auto &value:*aliases)if(auto *row=value.getAsObject())if(auto name=row->getString("source_function")) {
        if(row->getString("source_kind")=="macro") {
          auto target=row->getString("stock_function"),digest=row->getString("source_md5"),body=row->getString("source_body_sha256");auto line=row->getInteger("source_line");
          if(!target || !digest || !body || !line)llvm::report_fatal_error("invalid stock macro scope");
          macroAliases.push_back({name->str(),target->str(),digest->str(),body->str(),unsigned(*line)});
        } else {
          configuredNames.insert(name->str());
          auto target=row->getString("stock_function"),digest=row->getString("source_md5"),body=row->getString("source_body_sha256");auto line=row->getInteger("source_line");
          if(target && digest && body && line && *line>0 &&
              digest->size()==32 && digest->find_first_not_of("0123456789abcdef")==llvm::StringRef::npos &&
              body->size()==64 && body->find_first_not_of("0123456789abcdef")==llvm::StringRef::npos &&
              (*target=="bpf_rcu_read_lock" || *target=="bpf_rcu_read_unlock"))
            rcuAliases.push_back({name->str(),target->str(),digest->str(),body->str(),unsigned(*line)});
        }
      }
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
    struct Macros:RecursiveASTVisitor<Macros> {
      Consumer &owner;Macros(Consumer &o):owner(o){}
      bool VisitFunctionDecl(FunctionDecl *function) {
        for(auto *tag:function->specific_attrs<BTFDeclTagAttr>())
          if(tag->getBTFDeclTag().starts_with("ebpfos.source.macro:"))return true;
        if(function->doesThisDeclarationHaveABody()) {
          auto *body=function->getBody();owner.retainMacros(function,body);function->setBody(body);
        }
        return true;
      }
    } macros(*this);
    if(!macroAliases.empty())for(auto *declaration:declarations)macros.TraverseDecl(declaration);
    return true;
  }
  bool VisitCallExpr(CallExpr *call) {
    if(ebpfos::contexts::integerPredictionValue(call))return true;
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
  bool VisitVarDecl(VarDecl *variable) {
    // Clang represents an implicit C cleanup as an attribute/CFG element,
    // not a CallExpr. It still executes and must carry the callee's duties.
    if(auto *cleanup=variable->getAttr<CleanupAttr>())
      calls.insert(symbol(cleanup->getFunctionDecl()));
    return true;
  }
  bool TraverseFunctionDecl(FunctionDecl *f) {
    if(!f->doesThisDeclarationHaveABody() || !f->getIdentifier())return true;
    auto &sm=compiler.getSourceManager();auto *body=f->getBody();
    auto begin=sm.getExpansionLoc(body->getBeginLoc()),end=sm.getExpansionLoc(body->getEndLoc());
    if(begin.isInvalid() || end.isInvalid() || sm.getFileID(begin)!=sm.getFileID(end))return true;
    calls.clear();markers.clear();RecursiveASTVisitor<Consumer>::TraverseStmt(body);
    bool hasScope=false;
    for(auto &alias:rcuAliases)hasScope |= calls.count(alias.source);
    auto rcu=hasScope?ebpfos::native_set::sourceRcuCalls(f,
        [&](const FunctionDecl *callee){
          int effect=rcuEffect(callee);if(effect)return effect;
          return rcuPreservation.preserves(callee,
              [&](const FunctionDecl *target){return rcuEffect(target);})?2:0;
        }):ebpfos::native_set::SourceRcuCalls{};
    auto locallyProtected=[&](SourceLocation location) {
      bool found=false;
      for(auto &[statement,protectedHere]:rcu.protection) {
        auto first=sm.getExpansionLoc(statement->getBeginLoc()),last=sm.getExpansionLoc(statement->getEndLoc());
        if(first.isInvalid() || last.isInvalid() || sm.getFileID(first)!=sm.getFileID(location) ||
            sm.getFileID(last)!=sm.getFileID(location) || sm.getFileOffset(location)<sm.getFileOffset(first) ||
            sm.getFileOffset(location)>sm.getFileOffset(last))continue;
        if(!protectedHere)return false;
        found=true;
      }
      return found;
    };
    llvm::json::Array edges,effects,annotations;
    std::vector<ebpfos::contexts::SourceContextMarker> functionMarkers;
    for(auto &name:calls)edges.push_back(name);
    for(auto &event:state->events) {
      auto location=sm.getExpansionLoc(event.location);
      if(location.isInvalid() || sm.getFileID(location)!=sm.getFileID(begin) ||
          sm.getFileOffset(location)<sm.getFileOffset(begin) || sm.getFileOffset(location)>sm.getFileOffset(end))continue;
      auto resource=(event.effect=="requires_resource" || event.effect=="excludes_resource")?
          ebpfos::contexts::sourceArgument(f,event.argument):llvm::json::Value(nullptr);
      functionMarkers.push_back({event.location,event.effect,llvm::json::Value(resource),event.shared});
      effects.push_back(llvm::json::Object{{"effect",event.effect},{"macro",event.macro},
          {"file",sm.getFilename(location).str()},{"line",sm.getSpellingLineNumber(location)},
          {"local_rcu_held",event.effect=="requires_rcu" && locallyProtected(location)},
          {"resource",std::move(resource)},{"shared",event.shared}});
    }
    for(auto &event:markers) {
      auto location=sm.getExpansionLoc(event.location);
      functionMarkers.push_back({event.location,event.effect});
      effects.push_back(llvm::json::Object{{"effect",event.effect},{"macro",event.macro},
          {"file",sm.getFilename(location).str()},{"line",sm.getSpellingLineNumber(location)}});
    }
    for(auto *tag:f->specific_attrs<BTFDeclTagAttr>())annotations.push_back(tag->getBTFDeclTag().str());
    auto location=sm.getExpansionLoc(f->getLocation());
    std::string sourceUnit;
    if(auto file=sm.getFileEntryRefForID(sm.getMainFileID()))sourceUnit=file->getName().str();
    else sourceUnit=sm.getBufferName(sm.getLocForStartOfFile(sm.getMainFileID())).str();
    functions.push_back(llvm::json::Object{{"function",symbol(f)},{"source_name",f->getNameAsString()},
        {"file",sm.getFilename(location).str()},{"line",sm.getSpellingLineNumber(location)},
        {"translation_unit",sourceUnit},{"function_type",ebpfos::contexts::type(f->getASTContext(),f->getType())},
        {"source_md5",digest(location)},{"internal",f->getStorageClass()==SC_Static},
        {"forwarding_scope",forwardingScope(f)},
        {"calls",std::move(edges)},{"effects",std::move(effects)},{"annotations",std::move(annotations)},
        {"rcu_call_sites",std::move(rcu.calls)},{"derived_cfg",ebpfos::contexts::resourceCFG(f,functionMarkers)}});
    return true;
  }
  void HandleTranslationUnit(ASTContext &context)override {
    if(state->output.empty())return;
    TraverseDecl(context.getTranslationUnitDecl());std::error_code error;
    llvm::raw_fd_ostream out(state->output,error);if(error)llvm::report_fatal_error("cannot write source context effects");
    out<<llvm::json::Value(std::move(functions))<<'\n';
    ebpfos::contexts::Types types(context);types.TraverseDecl(context.getTranslationUnitDecl());
    llvm::raw_fd_ostream typeOutput(state->output+".types.json",error);
    if(error)llvm::report_fatal_error("cannot write source type facts");
    typeOutput<<llvm::json::Value(llvm::json::Object{{"records",std::move(types.records)},
        {"globals",std::move(types.globals)}})<<'\n';
  }
};
class Action:public PluginASTAction {
  std::shared_ptr<State> state=std::make_shared<State>();
  bool ParseArgs(const CompilerInstance &compiler,const std::vector<std::string>&args)override {
    if(args.size()>1)return false;
    if(!args.empty())state->output=args[0];
    else if(!compiler.getFrontendOpts().OutputFile.empty() && compiler.getFrontendOpts().OutputFile!="-")
      state->output=compiler.getFrontendOpts().OutputFile+".source-facts.json";
    return true;
  }
  std::unique_ptr<ASTConsumer>CreateASTConsumer(CompilerInstance &compiler,llvm::StringRef)override {
    compiler.getPreprocessor().addPPCallbacks(std::make_unique<Macros>(state,compiler));
    return std::make_unique<Consumer>(state,compiler);
  }
  ActionType getActionType()override{return CmdlineBeforeMainAction;}
};
}
static FrontendPluginRegistry::Add<Action> registration("ebpfos-source-context-effects","retain Linux source context obligations");
