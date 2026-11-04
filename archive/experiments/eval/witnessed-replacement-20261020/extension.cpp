// SPDX-License-Identifier: GPL-2.0-only
// Package an already-lowered Linux body as its unchanged BPF replacement.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
 if(argc!=4)return 2;llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
 auto module=llvm::parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],llvm::errs());return 3;}
 auto *function=module->getFunction(argv[2]);if(!function || function->isDeclaration())return 4;
 function->setSection(std::string("freplace/")+argv[2]);
 std::error_code error;llvm::raw_fd_ostream out(argv[3],error,llvm::sys::fs::OF_None);
 if(error)return 5;llvm::WriteBitcodeToFile(*module,out);return 0;
}
