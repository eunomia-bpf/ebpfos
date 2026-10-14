// SPDX-License-Identifier: GPL-2.0-only
// Remove only WK's old diagnostic entry before regenerating its caller.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 3) return 1;
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 1; }
  auto *entry = module->getFunction("__wk_load_test");
  if (!entry || entry->isDeclaration() || entry->getSection() != "syscall" ||
      !entry->use_empty()) return 2;
  entry->eraseFromParent();
  for (auto it = module->global_begin(); it != module->global_end();) {
    auto &global = *it++;
    StringRef name = global.getName();
    if (global.use_empty() && (name.starts_with("__wk_arg_") ||
        name.starts_with("__wk_scalar_") || name.starts_with("__wk_address_") ||
        name == "__wk_license")) global.eraseFromParent();
  }
  if (verifyModule(*module, &errs())) return 3;
  std::error_code error; raw_fd_ostream output(argv[2], error);
  if (error) return 4;
  WriteBitcodeToFile(*module, output);
}
