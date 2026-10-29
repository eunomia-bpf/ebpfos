// SPDX-License-Identifier: GPL-2.0-only
#include "../componentizer/idioms/finite_symbol_results.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[1],error,context);
 if(!module)return 2;
 module->setTargetTriple("bpf");
 if(!ebpfos::lowerFiniteSymbolResults(*module,true) || llvm::verifyModule(*module,&llvm::errs()))return 1;
 std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);
 if(ec)return 2;
 llvm::WriteBitcodeToFile(*module,output);
}
