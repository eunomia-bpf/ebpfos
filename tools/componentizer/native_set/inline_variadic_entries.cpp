// SPDX-License-Identifier: GPL-2.0-only
// Refresh every registered fixed-format variadic entry in one native IR pass.
#include "inline_variadic_bodies.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 4) {
    errs() << "usage: inline-variadic-entries NATIVE_IR NATIVE_DEF OUTPUT_IR\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  auto result = ebpfos::native_set::inlineVariadicEntries(*module, ebpfos::native_set::read(argv[2], false));
  if (verifyModule(*module, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(argv[3], ec); if (ec) return 1;
  WriteBitcodeToFile(*module, output);
  outs() << formatv("{0:2}\n", json::Value(std::move(result)));
}
