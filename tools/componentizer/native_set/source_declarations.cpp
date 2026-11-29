#include "llvm/Transforms/Utils/Mem2Reg.h"
#include "source_declaration_debug.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
// SPDX-License-Identifier: GPL-2.0-only
// Preserve actual extern C types which Clang omits from DWARF.
// The LLVM source pass consumes these compile-time witnesses before lowering.
// Fixed-signature imports need the same source evidence as variadic imports:
// a reconstructed image type cannot recover C flexible-array declarations.
#include "clang/AST/Attr.h"
#include "clang/AST/RecursiveASTVisitor.h"
#include "clang/Analysis/CFG.h"
#include "clang/Basic/Builtins.h"
#include "clang/Frontend/CompilerInstance.h"
#include "clang/Frontend/FrontendPluginRegistry.h"
#include "llvm/ADT/SmallString.h"
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <deque>
#include <map>
#include <optional>
#include <set>
using namespace clang;
namespace {
// A declaration's ellipsis names no types. Retain a scalar prefix only when
// the original body must read it on every returning path. This is a caller
// requirement, not permission to initialize anonymous registers or storage.
// The existing ABI and verifier consumers still own that decision.
class ScalarVariadicTail:public RecursiveASTVisitor<ScalarVariadicTail> {
 ASTContext &context;
 enum Kind {Start,End,Copy,Read};
 struct Event {Kind kind;unsigned first,second=0,type=0;};
 struct State {
  std::vector<int64_t> positions;
  std::vector<unsigned> required;
  bool operator==(const State &other)const {
   return positions==other.positions && required==other.required;
  }
 };
 std::map<const VarDecl *,unsigned> lists;
 std::map<const Stmt *,Event> events;
 std::set<const DeclRefExpr *> allowed;
 std::vector<const DeclRefExpr *> references;
 bool complete=true;
 std::optional<unsigned> list(const Expr *expression) {
  const auto *reference=dyn_cast<DeclRefExpr>(expression->IgnoreParenImpCasts());
  const auto *variable=reference?dyn_cast<VarDecl>(reference->getDecl()):nullptr;
  auto found=variable?lists.find(variable->getCanonicalDecl()):lists.end();
  if(found==lists.end())return {};
  allowed.insert(reference);return found->second;
 }
public:
 explicit ScalarVariadicTail(ASTContext &c):context(c){}
 bool VisitVarDecl(VarDecl *variable) {
  if(variable->hasAttr<CleanupAttr>())complete=false;
  if(variable->hasLocalStorage() && !isa<ParmVarDecl>(variable) &&
     context.hasSameUnqualifiedType(variable->getType(),context.getBuiltinVaListType()))
   lists.emplace(variable->getCanonicalDecl(),lists.size());
  return true;
 }
 bool VisitDeclRefExpr(DeclRefExpr *reference) {
  references.push_back(reference);return true;
 }
 bool VisitAsmStmt(AsmStmt *) {complete=false;return true;}
 bool TraverseLambdaExpr(LambdaExpr *) {complete=false;return true;}
 bool VisitVAArgExpr(VAArgExpr *expression) {
  auto type=expression->getType();auto input=list(expression->getSubExpr());
  if(!input || !type->isIntegerType() || type->isBooleanType() ||
     type->isDependentType() || (context.getIntWidth(type)!=32 &&
     context.getIntWidth(type)!=64) || context.getTypeAlign(type)>64)complete=false;
  else events.emplace(expression,Event{Read,*input,0,
      (context.getIntWidth(type)==64?2U:0U)+(type->isUnsignedIntegerType()?2U:1U)});
  return true;
 }
 bool VisitCallExpr(CallExpr *call) {
  const auto *function=call->getDirectCallee();
  unsigned builtin=function?function->getBuiltinID():0;
  if((builtin==Builtin::BI__builtin_va_start && call->getNumArgs()==2) ||
     (builtin==Builtin::BI__builtin_va_end && call->getNumArgs()==1)) {
   auto target=list(call->getArg(0));
   if(!target)complete=false;
   else events.emplace(call,Event{builtin==Builtin::BI__builtin_va_start?Start:End,*target});
  } else if(builtin==Builtin::BI__builtin_va_copy && call->getNumArgs()==2) {
   auto target=list(call->getArg(0)),source=list(call->getArg(1));
   if(!target || !source || *target==*source)complete=false;
   else events.emplace(call,Event{Copy,*target,*source});
  } else {
   // Unknown callees, frame inspection and alternate list protocols cannot
   // establish this complete source requirement. No executable call changes.
   complete=false;
  }
  return true;
 }
 std::optional<std::string> derive(FunctionDecl *function) {
  if(context.getLangOpts().CPlusPlus || !function->isVariadic() ||
     !function->doesThisDeclarationHaveABody())return {};
  TraverseStmt(function->getBody());
  for(auto *reference:references) {
   auto *variable=dyn_cast<VarDecl>(reference->getDecl());
   if(variable && lists.count(variable->getCanonicalDecl()) && !allowed.count(reference))complete=false;
  }
  if(!complete || lists.empty())return {};
  CFG::BuildOptions options;options.setAllAlwaysAdd();
  auto graph=CFG::buildCFG(function,function->getBody(),&context,options);
  if(!graph)return {};
  std::map<unsigned,State> entries;
  std::deque<const CFGBlock *> pending;
  State initial;initial.positions.assign(lists.size(),-1);
  entries.emplace(graph->getEntry().getBlockID(),initial);pending.push_back(&graph->getEntry());
  while(!pending.empty()) {
   const auto *block=pending.front();pending.pop_front();
   State state=entries.at(block->getBlockID());
   for(auto element:*block) {
    auto item=element.getAs<CFGStmt>();if(!item)continue;
    const auto *statement=item->getStmt();
    if(const auto *declaration=dyn_cast<DeclStmt>(statement))
     for(const auto *decl:declaration->decls())if(const auto *variable=dyn_cast<VarDecl>(decl)) {
      auto found=lists.find(variable->getCanonicalDecl());
      if(found!=lists.end())state.positions[found->second]=-1;
     }
    auto found=events.find(statement);if(found==events.end())continue;
    auto event=found->second;auto &position=state.positions[event.first];
    switch(event.kind) {
     case Start:position=0;break;
     case End:if(position<0)return {};position=-1;break;
     case Copy:
      if(state.positions[event.second]<0)return {};
      position=state.positions[event.second];break;
     case Read:
      if(position<0 || position>=UINT32_MAX)return {};
      if(uint64_t(position)==state.required.size())state.required.push_back(event.type);
      else if(uint64_t(position)>state.required.size() || state.required[position]!=event.type)return {};
      ++position;break;
    }
   }
   for(auto successor:block->succs())if(const auto *next=successor.getReachableBlock()) {
    auto [entry,inserted]=entries.emplace(next->getBlockID(),state);
    // A different position or demand at a join (including a back edge) does
    // not prove a fixed prefix. Equal states close loops without a budget.
    if(!inserted && !(entry->second==state))return {};
    if(inserted)pending.push_back(next);
   }
  }
  auto exit=entries.find(graph->getExit().getBlockID());
  if(exit==entries.end() || exit->second.required.empty())return {};
  // A nonreturning path is still a valid call. A loop before the prefix was
  // read cannot justify requiring that prefix from all Native callers.
  std::map<unsigned,unsigned> beforePrefix;
  for(const auto &[id,state]:entries) {
   if(state.required.size()>exit->second.required.size() ||
      !std::equal(state.required.begin(),state.required.end(),exit->second.required.begin()))return {};
   if(state.required.size()<exit->second.required.size())beforePrefix.emplace(id,0);
  }
  for(const auto *block:*graph)if(beforePrefix.count(block->getBlockID()))
   for(auto successor:block->succs())if(const auto *next=successor.getReachableBlock()) {
    auto found=beforePrefix.find(next->getBlockID());
    if(found!=beforePrefix.end())++found->second;
   }
  std::deque<const CFGBlock *> acyclic;
  for(const auto *block:*graph) {
   auto found=beforePrefix.find(block->getBlockID());
   if(found!=beforePrefix.end() && !found->second)acyclic.push_back(block);
  }
  while(!acyclic.empty()) {
   const auto *block=acyclic.front();acyclic.pop_front();beforePrefix.erase(block->getBlockID());
   for(auto successor:block->succs())if(const auto *next=successor.getReachableBlock()) {
    auto found=beforePrefix.find(next->getBlockID());
    if(found!=beforePrefix.end() && !--found->second)acyclic.push_back(next);
   }
  }
  if(!beforePrefix.empty())return {};
  std::string types;
  for(unsigned type:exit->second.required) {
   if(!types.empty())types+=',';
   types+=type==1?"s32":type==2?"u32":type==3?"s64":"u64";
  }
  return types;
 }
};
class Consumer:public ASTConsumer,public RecursiveASTVisitor<Consumer> {
 CompilerInstance &compiler;
 std::set<VarDecl *> seen;
 std::vector<VarDecl *> variables;
 std::set<FunctionDecl *> seenFunctions;
 std::vector<FunctionDecl *> functions;
 bool definitionsOnly;
 bool abiTypesOnly;
 std::set<const FunctionDecl *> tailAnalyzed;
 void scalarTail(FunctionDecl *function) {
  if(!function->isVariadic() || !function->doesThisDeclarationHaveABody() ||
     !tailAnalyzed.insert(function).second)return;
  for(const auto *attribute:function->specific_attrs<BTFDeclTagAttr>())
   if(attribute->getBTFDeclTag().starts_with("native:variadic_scalar_tail:"))return;
  auto required=ScalarVariadicTail(compiler.getASTContext()).derive(function);
  if(required)function->addAttr(BTFDeclTagAttr::CreateImplicit(compiler.getASTContext(),
      "native:variadic_scalar_tail:"+*required));
 }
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
     !function->getIdentifier() || function->hasAttr<AnnotateAttr>())return false;
  for(auto *attribute:function->specific_attrs<BTFDeclTagAttr>())
   if(!attribute->isImplicit() ||
      !attribute->getBTFDeclTag().starts_with("native:variadic_scalar_tail:"))return false;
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
   bool VisitFunctionDecl(FunctionDecl *function) {owner.scalarTail(function);return true;}
  } aliases(*this);
  for(auto *declaration:group)aliases.TraverseDecl(declaration);
  return true;
 }
 // Selected definitions also need the actual C types of extern objects.
 bool VisitVarDecl(VarDecl *variable) {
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
    auto &manager=context.getSourceManager();
    name="__ebpfos_source_function_type_"+
         manager.getFilename(function->getLocation()).str()+"__"+function->getNameAsString();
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

namespace {
struct SourceWitnessArguments : llvm::PassInfoMixin<SourceWitnessArguments> {
  llvm::PreservedAnalyses run(llvm::Module &module,
                             llvm::ModuleAnalysisManager &) {
    return ebpfos::native_set::sourceWitnessArgumentRanges(module)
               ? llvm::PreservedAnalyses::none()
               : llvm::PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "source-witness-arguments", LLVM_VERSION_STRING,
          [](llvm::PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](llvm::ModulePassManager &manager, llvm::OptimizationLevel) {
                  manager.addPass(llvm::createModuleToFunctionPassAdaptor(llvm::PromotePass()));
                  manager.addPass(SourceWitnessArguments());
                });
          }};
}
