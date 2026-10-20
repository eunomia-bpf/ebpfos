// SPDX-License-Identifier: GPL-2.0-only
// An agent's compiler-policy proposal: inline component-internal leaf bodies.
// Inline assembly is an instruction in the body, not an outgoing callee.
// The normal compiler still lowers its effects and the verifier checks them.
// Uses LLVM IR and ordinary always-inlining; never edits emitted BPF.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 3;}
 unsigned changed=0;
 for(auto &function:*module) {
  function.removeFnAttr(llvm::Attribute::OptimizeForSize);
  function.removeFnAttr(llvm::Attribute::MinSize);
  if(function.isDeclaration() || function.getName()==argv[3])continue;
  bool leaf=true;
  for(auto &block:function)for(auto &instruction:block)
   if(auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction))
    if(!call->isInlineAsm() && (!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic()))leaf=false;
  if(!leaf)continue;
  function.removeFnAttr(llvm::Attribute::NoInline);
  function.addFnAttr(llvm::Attribute::AlwaysInline);++changed;
 }
 std::error_code error;llvm::raw_fd_ostream output(argv[2],error,llvm::sys::fs::OF_None);
 if(error)return 4;
 llvm::WriteBitcodeToFile(*module,output);
 llvm::outs()<<"component_internal_leaves="<<changed<<'\n';return 0;
}
