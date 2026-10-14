// SPDX-License-Identifier: GPL-2.0-only
// Place source members in caller context while preserving independently checked
// reader contracts. Making an untrusted reader static erases its BTF entry
// contract; an address reloaded from component storage then becomes a scalar
// at its next dereference. The reader body still verifies independently.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/IPO/Internalize.h"
#include <set>
#include <string>
int main(int argc,char **argv) {
 if(argc<4){llvm::errs()<<"usage: context-object INPUT.bc OUTPUT.bc EXPORT...\n";return 2;}
 llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 1;}
 std::set<std::string> exports(argv+3,argv+argc);
 llvm::internalizeModule(*module,[&](const llvm::GlobalValue &value){
  auto *function=llvm::dyn_cast<llvm::Function>(&value);
  return exports.count(value.getName().str()) ||
    (function && function->hasFnAttribute("ebpfos.checked.read"));
 });
 std::error_code error;llvm::raw_fd_ostream output(argv[2],error,llvm::sys::fs::OF_None);
 if(error){llvm::errs()<<error.message()<<'\n';return 1;}
 llvm::WriteBitcodeToFile(*module,output);return 0;
}
