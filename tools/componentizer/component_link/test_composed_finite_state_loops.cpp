// SPDX-License-Identifier: GPL-2.0-only
#ifndef COMPOSED_HEADER
#define COMPOSED_HEADER "composed_source_loops.h"
#endif
#include COMPOSED_HEADER
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
int main(int argc, char **argv) {
  if (argc != 3) return 1;
  llvm::LLVMContext context;
  llvm::SMDiagnostic diagnostic;
  auto module = llvm::parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], llvm::errs()); return 2; }
  component_link::lowerComposedSourceLoops(*module);
  if (llvm::verifyModule(*module, &llvm::errs())) return 3;
  std::error_code error;
  llvm::raw_fd_ostream output(argv[2], error, llvm::sys::fs::OF_None);
  if (error) return 4;
  llvm::WriteBitcodeToFile(*module, output);
}
