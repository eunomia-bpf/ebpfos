// SPDX-License-Identifier: GPL-2.0-only
#include "finite_symbol_results.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=3)return 1;
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);
  if(!module) {error.print(argv[0],llvm::errs());return 1;}
  llvm::errs()<<"changed="<<ebpfos::lowerFiniteSymbolResults(*module)<<'\n';
  if(llvm::verifyModule(*module,&llvm::errs()))return 2;
  std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);if(ec)return 3;
  llvm::WriteBitcodeToFile(*module,output);return 0;
}
