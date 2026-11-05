// SPDX-License-Identifier: GPL-2.0-only
// Namespace prepared definitions and specialize recorded source inputs.
// The publisher owns assumption validity; the original entry ABI is retained.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Verifier.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include <set>
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc, char **argv) {
 if (argc < 4) {
  llvm::errs() << "usage: version-object INPUT.bc OUTPUT.bc PREFIX [--inline-internal] [--share-data] [--constant-argument=FUNCTION:INDEX:VALUE] [--constant-field=FUNCTION:INDEX:OFFSET:GLOBAL] [--inline-chain=ROOT]\n"; return 2;
 }
 bool inlineInternal=false,shareData=false;
 llvm::SmallVector<llvm::StringRef,4> constants;
 llvm::SmallVector<llvm::StringRef,4> fields;
 std::set<std::string> chainRoots;
 for(int i=4;i<argc;++i) {
  llvm::StringRef option(argv[i]);
  if(option=="--inline-internal" && !inlineInternal)inlineInternal=true;
  else if(option=="--share-data" && !shareData)shareData=true;
  else if(option.consume_front("--constant-argument="))constants.push_back(option);
  else if(option.consume_front("--constant-field="))fields.push_back(option);
  else if(option.consume_front("--inline-chain="))chainRoots.insert(option.str());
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
 // A scoped immutable pointer field is a producer assumption. Substitute
 // uses while retaining the load, including volatile and atomic effects.
 // LLVM folds the selected operations table and inlines direct callees.
 // No validation or runtime guard is added.
 for(auto option:fields) {
  auto named=option.split(':');auto argument=named.second.split(':');
  auto field=argument.second.split(':');unsigned index=0;int64_t offset=0;
  argument.first.getAsInteger(10,index);field.first.getAsInteger(0,offset);
  for(auto &function:*module) {
   if(function.getName()!=named.first)continue;
   for(auto &input:function.args()) {
    if(input.getArgNo()!=index)continue;
    for(auto &instruction:llvm::instructions(function)) {
     auto *load=llvm::dyn_cast<llvm::LoadInst>(&instruction);
     if(!load || !load->getType()->isPointerTy())continue;
     int64_t actual=0;
     auto *base=llvm::GetPointerBaseWithConstantOffset(load->getPointerOperand(),actual,
                                                     module->getDataLayout());
     if(base!=&input || actual!=offset)continue;
     for(auto &global:module->globals())if(global.getName()==field.second) {
      load->replaceAllUsesWith(llvm::ConstantExpr::getPointerCast(&global,load->getType()));
      llvm::errs()<<"ASSUMED_FIELD "<<named.first<<' '<<index<<' '<<offset<<' '<<field.second<<'\n';
     }
    }
   }
  }
 }
 
 llvm::StringRef prefix(argv[3]);
 for (auto &function : *module) {
  if (function.isDeclaration()) continue;
  bool privateChain=!chainRoots.empty() && !chainRoots.count(function.getName().str());
  if (!prefix.empty()) function.setName(prefix+function.getName());
  if (privateChain) {
   function.setLinkage(llvm::GlobalValue::InternalLinkage);
   function.removeFnAttr(llvm::Attribute::NoInline);
  }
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
