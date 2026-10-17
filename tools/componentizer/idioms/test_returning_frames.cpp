// SPDX-License-Identifier: GPL-2.0-only
#include "returning_loop_steps.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"

// The in-process compiler uses cut() without the standalone tool's preflight.
// Refusing a frame-dependent body must leave that caller's module untouched.
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  llvm::LLVMContext context;
  llvm::SMDiagnostic error;
  auto module = llvm::parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], llvm::errs()); return 3; }
  auto *source = module->getFunction("source");
  if (!source || source->arg_size() != 2) return 4;
  std::string before, after;
  llvm::raw_string_ostream first(before); module->print(first, nullptr);
  auto plan = ebpfos::returning_steps::cut(*source, *source->getArg(1));
  llvm::raw_string_ostream second(after); module->print(second, nullptr);
  if (plan || plan.error != "source_frame_dependency" || before != after) return 5;
  llvm::outs() << "source frame refused before mutation\n";
  return 0;
}
