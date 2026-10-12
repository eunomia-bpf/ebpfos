// SPDX-License-Identifier: GPL-2.0-only
// Host integration diagnostic: real body summaries and unchanged caller data.
#include "buffer_suffix_sets.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
  if (argc!=3)return 2;
  llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
  auto module=llvm::parseIRFile(argv[1],diagnostic,context);
  if (!module){diagnostic.print(argv[0],llvm::errs());return 2;}
  for (llvm::Function &function:*module)
    if (!function.isDeclaration())ebpfos::describeUnsignedResultBounds(function);
  ebpfos::lowerBufferSuffixSets(*module);
  if (llvm::verifyModule(*module,&llvm::errs()))return 2;
  std::error_code error;llvm::raw_fd_ostream out(argv[2],error);
  if (error)return 2;
  module->print(out,nullptr);return 0;
}
