// SPDX-License-Identifier: GPL-2.0-only
// Resolve absent native imports from the census's already compiled bodies.
#include "source_imports.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 5) return 2;
  auto input = MemoryBuffer::getFile(argv[3]);
  if (!input) return 2;
  auto parsed = json::parse((*input)->getBuffer());
  auto *providers = parsed ? parsed->getAsObject() : nullptr;
  if (!providers) return 2;
  std::ifstream names(argv[4]);
  if (!names) return 2;
  std::set<std::string> native;
  for (std::string name; std::getline(names, name);) native.insert(name);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  if (!aot::linkSourceImports(*module, *providers, native)) return 1;
  if (verifyModule(*module, &errs())) return 1;
  std::error_code error;
  raw_fd_ostream output(argv[2], error);
  if (error) return 2;
  WriteBitcodeToFile(*module, output);
}
