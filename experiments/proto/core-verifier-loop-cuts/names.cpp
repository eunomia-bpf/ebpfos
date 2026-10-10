// SPDX-License-Identifier: GPL-2.0-only
// The prepared image's numbering, without reading any function body.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext c; SMDiagnostic error;
  auto m = getLazyIRFileModule(argv[1], error, c, true);
  if (!m) { error.print(argv[0], errs()); return 1; }
  outs() << "id\tfunction\n";
  unsigned id = 0;
  for (Function &f : *m) {
    if (f.isDeclaration() || f.isIntrinsic()) continue;
    outs() << id++ << '\t' << f.getName() << '\n';
  }
}
