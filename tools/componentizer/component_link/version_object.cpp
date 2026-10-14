// SPDX-License-Identifier: GPL-2.0-only
// Namespace a prepared component's definitions; optional internal-function
// inlining changes ordinary optimization without specializing source operations.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc, char **argv) {
 if (argc < 4) {
  llvm::errs() << "usage: version-object INPUT.bc OUTPUT.bc PREFIX [--inline-internal] [--share-data]\n"; return 2;
 }
 bool inlineInternal=false,shareData=false;
 for(int i=4;i<argc;++i) {
  llvm::StringRef option(argv[i]);
  if(option=="--inline-internal" && !inlineInternal)inlineInternal=true;
  else if(option=="--share-data" && !shareData)shareData=true;
  else {llvm::errs()<<"unknown or repeated version option: "<<option<<'\n';return 2;}
 }
 llvm::LLVMContext context; llvm::SMDiagnostic diagnostic;
 auto module = llvm::parseIRFile(argv[1], diagnostic, context);
 if (!module) { diagnostic.print(argv[0], llvm::errs()); return 1; }
 llvm::StringRef prefix(argv[3]);
 for (auto &function : *module) {
  if (function.isDeclaration()) continue;
  if (!prefix.empty()) function.setName(prefix+function.getName());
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
