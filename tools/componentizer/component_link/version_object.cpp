// SPDX-License-Identifier: GPL-2.0-only
// Namespace prepared definitions and specialize recorded source inputs.
// The publisher owns assumption validity; the original entry ABI is retained.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "code_dependencies.h"
#include "../whole_kernel/native_sequence_inputs.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripDeadPrototypes.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Verifier.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include <set>
#include <map>
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc, char **argv) {
 if (argc < 4) {
  llvm::errs() << "usage: version-object INPUT.bc OUTPUT.bc PREFIX [--inline-internal] [--share-data] [--constant-argument=FUNCTION:INDEX:VALUE] [--constant-field=FUNCTION:INDEX:OFFSET:GLOBAL] [--constant-global=GLOBAL:VALUE] [--inline-chain=ROOT] [--extract-chain] [--unroll-count=N]\n"; return 2;
 }
 bool inlineInternal=false,shareData=false,extractChain=false;
 unsigned unrollCount=0;
 llvm::SmallVector<llvm::StringRef,4> constants;
 llvm::SmallVector<llvm::StringRef,4> fields;
 llvm::SmallVector<llvm::StringRef,4> globals;
 std::set<std::string> chainRoots;
 for(int i=4;i<argc;++i) {
  llvm::StringRef option(argv[i]);
  if(option=="--inline-internal" && !inlineInternal)inlineInternal=true;
  else if(option=="--share-data" && !shareData)shareData=true;
  else if(option=="--extract-chain")extractChain=true;
  else if(option.consume_front("--constant-argument="))constants.push_back(option);
  else if(option.consume_front("--constant-field="))fields.push_back(option);
  else if(option.consume_front("--constant-global="))globals.push_back(option);
  else if(option.consume_front("--inline-chain="))chainRoots.insert(option.str());
  else if(option.consume_front("--unroll-count="))option.getAsInteger(10,unrollCount);
  else {llvm::errs()<<"unknown or repeated version option: "<<option<<'\n';return 2;}
 }
 llvm::LLVMContext context; llvm::SMDiagnostic diagnostic;
 auto module = llvm::parseIRFile(argv[1], diagnostic, context);
 if (!module) { diagnostic.print(argv[0], llvm::errs()); return 1; }
 // These are producer assumptions, not inferred invariants or admission.
 // Keep the entry ABI: only uses in the existing source body become constants.
 // The publisher must bind a scope satisfying them and retire before mutation.
 llvm::DenseMap<llvm::Argument *,int64_t> assumed;
 for(auto option:constants) {
  auto named=option.split(':');auto argument=named.second.split(':');
  unsigned index;int64_t value;
  auto *function=module->getFunction(named.first);
  if(!function || function->isDeclaration() || argument.first.getAsInteger(10,index) ||
     argument.second.getAsInteger(0,value) || index>=function->arg_size() ||
     !function->getArg(index)->getType()->isIntegerTy()) {
   llvm::errs()<<"invalid scalar argument assumption: "<<option<<'\n';return 2;
  }
  auto *input=function->getArg(index);
  auto previous=assumed.try_emplace(input,value);
  if(!previous.second && previous.first->second!=value) {
   llvm::errs()<<"conflicting scalar argument assumption: "<<option<<'\n';return 2;
  }
  input->replaceAllUsesWith(llvm::ConstantInt::getSigned(input->getType(),value));
  llvm::errs()<<"ASSUMED_ARGUMENT "<<named.first<<' '<<index<<' '<<value<<'\n';
 }
 // A scalar global is a configuration value the body reads at run time
 // (init_on_alloc is a static key; mmap_min_addr is a plain unsigned long).
 // Folding that read makes the configuration part of this body, which is what
 // a per-process configuration version is; the rule above holds, the scope
 // must satisfy the value.
 for(auto option:globals) {
  auto named=option.split(':');int64_t value;
  auto *global=module->getGlobalVariable(named.first);
  if(!global || named.second.getAsInteger(0,value)) {
   llvm::errs()<<"invalid scalar global assumption: "<<option<<'\n';return 2;
  }
  // static_branch_maybe reads the key as a plain integer load of the global
  // (static_key's single word), so every integer-typed read of the named
  // global is that configuration value. A load of it as a pointer is a
  // different object and keeps its own type.
  llvm::SmallVector<llvm::LoadInst *,8> loads;
  for(auto *user:global->users()) {
   auto *load=llvm::dyn_cast<llvm::LoadInst>(user);
   if(!load || !load->getType()->isIntegerTy())continue;
   loads.push_back(load);
  }
  if(loads.empty()) {
   llvm::errs()<<"invalid scalar global assumption: "<<option<<'\n';return 2;
  }
  for(auto *load:loads) {
   auto *type=llvm::cast<llvm::IntegerType>(load->getType());
   load->replaceAllUsesWith(llvm::ConstantInt::getSigned(type,value));
   load->eraseFromParent();
  }
  llvm::errs()<<"ASSUMED_GLOBAL "<<named.first<<' '<<value<<'\n';
 }
 // A scoped immutable pointer field is a producer assumption. Substitute
 // uses while retaining the load, including volatile and atomic effects.
 // LLVM folds a guarded select whose condition folds, and inlines direct
 // callees.
 //
 // The assumption must hold by construction for every object the version's
 // scope touches - no compare and no select is inserted on the path
 // (verifier-scope.md: "nothing is inserted on an ordinary call path";
 // paper-milestones.md M8: "with no added dispatch"). A field that is per
 // object, such as file.f_op, is therefore bound through the per-object
 // scope: the version applies to the files whose f_op is the assumed table,
 // and a process- or cgroup-scoped version may assume only what holds for
 // every object it touches. The substitution below is unconditional, so a
 // publisher that binds such a version to a scope containing a file with
 // another table serves that file from this table: the regression test is
 // codegen/e2-whole-chain/perfile-analysis.md (the ext4 file must be bound to
 // a version that assumes its own table, or read through the original).
 for(auto option:fields) {
  auto named=option.split(':');auto argument=named.second.split(':');
  auto field=argument.second.split(':');unsigned index=0;
  argument.first.getAsInteger(10,index);
  llvm::SmallVector<llvm::StringRef,4> parts;field.first.split(parts,',');
  llvm::SmallVector<int64_t,4> offsets;
  for(auto part:parts) {int64_t offset=0;part.getAsInteger(0,offset);offsets.push_back(offset);}
  for(auto &function:*module) {
   if(function.getName()!=named.first)continue;
   for(auto &input:function.args()) {
    if(input.getArgNo()!=index)continue;
    for(auto &instruction:llvm::instructions(function)) {
     auto *load=llvm::dyn_cast<llvm::LoadInst>(&instruction);
     if(!load || !load->getType()->isPointerTy())continue;
     llvm::Value *address=load->getPointerOperand();bool matches=true;
     for(unsigned depth=offsets.size();depth;--depth) {
      int64_t actual=0;
      auto *base=llvm::GetPointerBaseWithConstantOffset(address,actual,module->getDataLayout());
      if(actual!=offsets[depth-1]) {matches=false;break;}
      if(depth==1)matches=base==&input;
      else {
       auto *parent=llvm::dyn_cast<llvm::LoadInst>(base);
       if(!parent || !parent->getType()->isPointerTy()) {matches=false;break;}
       address=parent->getPointerOperand();
      }
     }
     if(!matches)continue;
     if(auto *global=module->getNamedValue(field.second)) {
      // Unconditional: the scope is what makes the assumption true.
      load->replaceAllUsesWith(llvm::ConstantExpr::getPointerCast(global,load->getType()));
      llvm::errs()<<"ASSUMED_FIELD "<<named.first<<' '<<index<<' '<<field.first<<' '<<field.second<<'\n';
     }
    }
   }
  }
 }

 // Discover code from the requested roots after substituting the recorded
 // assumptions. The same dependency walker covers direct calls, callback
 // values and referenced data initializers; no private member list is supplied.
 if(extractChain) {
  component_link::CodeDependencies dependencies;
  std::set<llvm::Function *> reached;
  llvm::SmallVector<llvm::Function *,32> pending;
  for(auto &function:*module)
   if(chainRoots.count(function.getName().str())) {
    reached.insert(&function);pending.push_back(&function);
   }
  for(size_t i=0;i<pending.size();++i)
   for(auto *callee:dependencies.forFunction(*pending[i]))
    if(!callee->isDeclaration() && reached.insert(callee).second)
     pending.push_back(callee);
  for(auto &function:*module)
   if(!function.isDeclaration() && !reached.count(&function))function.deleteBody();
  // Inline assembly names a constant by the kernel symbol of its allocation.
  // Linking units that carry the same native string keeps one copy under that
  // name and renames further copies "name.N", which no kernel symbol answers.
  // Repoint every asm operand to the base-named copy here, before dead-code
  // elimination can drop that copy because no body references it: the loader
  // resolves the operand's name in the running kernel's symbol table, and a
  // private closure that keeps only the ".N" spelling is unloadable
  // (measured: object-0.o kept 463 suffixed copies and left .str.4.28224
  // undefined).
  ebpfos::canonicalizeNativeSequenceConstants(*module);
  // Whole-module retention lists describe the original kernel, not this
  // private closure. Ordinary LLVM DCE then removes unrelated shared data.
  for(auto name:{"llvm.used","llvm.compiler.used"})
   if(auto *global=module->getGlobalVariable(name))global->eraseFromParent();
  std::map<std::string,llvm::GlobalValue::LinkageTypes> linkage;
  for(auto &global:module->globals())
   if(!global.isDeclaration() && !global.hasAppendingLinkage()) {
    linkage.emplace(global.getName().str(),global.getLinkage());
    global.setLinkage(llvm::GlobalValue::InternalLinkage);
   }
  for(auto &alias:module->aliases()) {
   linkage.emplace(alias.getName().str(),alias.getLinkage());
   alias.setLinkage(llvm::GlobalValue::InternalLinkage);
  }
  llvm::LoopAnalysisManager loops;
  llvm::FunctionAnalysisManager functions;
  llvm::CGSCCAnalysisManager callGraph;
  llvm::ModuleAnalysisManager modules;
  llvm::PassBuilder builder;
  builder.registerModuleAnalyses(modules);
  builder.registerCGSCCAnalyses(callGraph);
  builder.registerFunctionAnalyses(functions);
  builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops, functions, callGraph, modules);
  llvm::ModulePassManager cleanup;
  cleanup.addPass(llvm::GlobalDCEPass());
  cleanup.addPass(llvm::StripDeadPrototypesPass());
  cleanup.run(*module, modules);
  for(auto &global:module->globals()) {
   auto original=linkage.find(global.getName().str());
   if(original!=linkage.end())global.setLinkage(original->second);
  }
  for(auto &alias:module->aliases()) {
   auto original=linkage.find(alias.getName().str());
   if(original!=linkage.end())alias.setLinkage(original->second);
  }
  module->setModuleInlineAsm("");
 }

 llvm::StringRef prefix(argv[3]);
 for (auto &function : *module) {
  if (function.isDeclaration()) continue;
  if(unrollCount) {
   // Earlier optimization may have disabled repeated unrolling. A requested
   // implementation variant replaces only those hints, on every member loop;
   // LLVM's own unroller still owns the transformation and remainder loops.
   llvm::DominatorTree dominators(function);
   llvm::LoopInfo loops(dominators);
   for(auto *loop:loops.getLoopsInPreorder()) {
    llvm::SmallVector<llvm::Metadata *,8> hints{nullptr};
    if(auto *old=loop->getLoopID())for(unsigned i=1;i<old->getNumOperands();++i) {
     auto *node=llvm::dyn_cast<llvm::MDNode>(old->getOperand(i));
     auto *name=node&&node->getNumOperands()?llvm::dyn_cast<llvm::MDString>(node->getOperand(0)):nullptr;
     if(!name||!name->getString().starts_with("llvm.loop.unroll."))hints.push_back(old->getOperand(i));
    }
    hints.push_back(llvm::MDNode::get(context,{
     llvm::MDString::get(context,"llvm.loop.unroll.count"),
     llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt32Ty(context),unrollCount))}));
    auto *identity=llvm::MDNode::getDistinct(context,hints);
    identity->replaceOperandWith(0,identity);loop->setLoopID(identity);
   }
  }
  bool privateChain=!chainRoots.empty() && !chainRoots.count(function.getName().str());
  if (!prefix.empty()) function.setName(prefix+function.getName());
  if (privateChain) function.setLinkage(llvm::GlobalValue::InternalLinkage);
  if (inlineInternal && function.hasLocalLinkage()) {
   function.removeFnAttr(llvm::Attribute::NoInline);
   function.addFnAttr(llvm::Attribute::AlwaysInline);
  }
 }
 for (auto &global : module->globals())
  if (!shareData && !global.isDeclaration() && !global.getName().starts_with("llvm.") && !prefix.empty())
   global.setName(prefix+global.getName());
 for (auto &alias : module->aliases())
  if (!prefix.empty() && (!shareData || llvm::isa<llvm::Function>(alias.getAliaseeObject())))
   alias.setName(prefix+alias.getName());
 std::error_code error; llvm::raw_fd_ostream output(argv[2], error, llvm::sys::fs::OF_None);
 if (error) { llvm::errs() << error.message() << '\n'; return 1; }
 llvm::WriteBitcodeToFile(*module, output); return 0;
}
