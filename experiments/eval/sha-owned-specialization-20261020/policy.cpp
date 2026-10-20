// SPDX-License-Identifier: GPL-2.0-only
// Component-local optimization: only its typed command export stays public.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/IPO/Internalize.h"
#include <string>
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 bool inlinePrivate=argc==4 && std::string(argv[3])=="inline-private";
 if(argc==4 && !inlinePrivate)return 2;llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 3;}
 llvm::internalizeModule(*module,[](const llvm::GlobalValue &value){return value.getName()=="rt_sha_apply" || value.getName()=="wk_sha_owned" || value.getName()=="wk_sha_license";});
 for(auto &function:*module)if(!function.isDeclaration()) {
  function.removeFnAttr(llvm::Attribute::AlwaysInline);
  function.removeFnAttr(llvm::Attribute::NoInline);
  if(inlinePrivate && function.getName()!="rt_sha_apply") {
   function.removeFnAttr(llvm::Attribute::OptimizeForSize);
   function.removeFnAttr(llvm::Attribute::MinSize);
   function.addFnAttr(llvm::Attribute::AlwaysInline);
  }else function.addFnAttr(llvm::Attribute::NoInline);
 }
 std::error_code error;llvm::raw_fd_ostream output(argv[2],error,llvm::sys::fs::OF_None);
 if(error)return 4;llvm::WriteBitcodeToFile(*module,output);return 0;
}
