// SPDX-License-Identifier: GPL-2.0-only
// Focused compiler fixture: the production declaration binder, without storage.
#include "source_static_functions.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
  auto module=llvm::parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],llvm::errs());return 3;}
  auto changed=ebpfos::native_set::bindSourceStaticFunctions(*module,argv[2]);
  if(llvm::verifyModule(*module,&llvm::errs()))return 4;
  std::error_code error;llvm::raw_fd_ostream out(argv[3],error);
  if(error)return 5;
  llvm::WriteBitcodeToFile(*module,out);
  llvm::outs()<<changed<<'\n';return 0;
}
