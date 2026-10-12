// SPDX-License-Identifier: GPL-2.0-only
// Host query of exact RSP transport; no assembly instruction is executed.
#include "asm_file_binding.h"
#include "asm_register_results.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
  if (argc!=3) return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if (!module) {diagnostic.print(argv[0],errs());return 2;}
  unsigned count=0;
  for (auto &function:*module) if (!function.isDeclaration())
    count+=asm_lifter::closeMergedStackIdentities(function);
  if (verifyModule(*module,&errs())) return 2;
  std::error_code error;raw_fd_ostream output(argv[2],error);
  if (error) return 2;
  module->print(output,nullptr);
  outs()<<count<<'\n';return 0;
}
