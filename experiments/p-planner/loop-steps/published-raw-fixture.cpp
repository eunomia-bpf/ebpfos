// SPDX-License-Identifier: GPL-2.0-only
// Fixture-only: use the existing public context/u32 slot, not native routing.
// This changes the admission vehicle after the production loop pass ran.
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc, char **argv) {
  if (argc != 3) return 2;
  llvm::LLVMContext context;
  llvm::SMDiagnostic error;
  auto module = llvm::parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], llvm::errs()); return 1; }
  auto *root = module->getFunction("ebpfos_program");
  if (!root || !root->getMetadata("ebpfos.route.admission")) return 1;
  root->setSection("raw_tracepoint");
  std::error_code failure;
  llvm::raw_fd_ostream output(argv[2], failure, llvm::sys::fs::OF_None);
  if (failure) return 1;
  llvm::WriteBitcodeToFile(*module, output);
  return 0;
}
