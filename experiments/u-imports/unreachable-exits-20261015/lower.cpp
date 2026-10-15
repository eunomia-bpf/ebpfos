// SPDX-License-Identifier: GPL-2.0-only
#include "tools/componentizer/component_link/unreachable_exits.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=3)return 1;
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],llvm::errs());return 2;}
  unsigned count=component_link::materializeUnreachableExits(*module);
  llvm::outs()<<"UNREACHABLE_EXITS "<<count<<'\n';
  if(llvm::verifyModule(*module,&llvm::errs()))return 3;
  std::error_code ec;llvm::raw_fd_ostream out(argv[2],ec);
  if(ec)return 4;llvm::WriteBitcodeToFile(*module,out);
}
