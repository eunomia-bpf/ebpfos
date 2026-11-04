// SPDX-License-Identifier: GPL-2.0-only
// A separate agent policy: optimize every body for speed, preserve call boundaries.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
#include <string>
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 3;}
 unsigned changed=0;
 for(auto &function:*module)if(!function.isDeclaration()) {
  if(std::string(argv[3])=="native-no-fentry"){function.removeFnAttr("fentry-call");++changed;continue;}
  function.removeFnAttr(llvm::Attribute::OptimizeForSize);
  function.removeFnAttr(llvm::Attribute::MinSize);
  function.removeFnAttr(llvm::Attribute::AlwaysInline);
  function.addFnAttr(llvm::Attribute::NoInline);++changed;
 }
 std::error_code error;llvm::raw_fd_ostream output(argv[2],error,llvm::sys::fs::OF_None);
 if(error)return 4;llvm::WriteBitcodeToFile(*module,output);
 llvm::outs()<<"separately_optimized_bodies="<<changed<<'\n';return 0;
}
