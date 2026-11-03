// SPDX-License-Identifier: GPL-2.0-only
// Recover original section metadata before the BPF admission object repacks it.
#include "llvm/IR/Function.h"
#include "../componentizer/sections/native_sections.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"

int main(int argc, char **argv) {
  if (argc != 3) return 2;
  llvm::LLVMContext context;
  llvm::SMDiagnostic diagnostic;
  auto module = llvm::parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], llvm::errs()); return 1; }
  llvm::json::Object sections;
  for (llvm::Function &function : *module)
    if (!function.isDeclaration())
      sections[function.getName()] = function.hasFnAttribute(ebpfos::NativeSection) ?
          function.getFnAttribute(ebpfos::NativeSection).getValueAsString() :
          function.getSection().empty() ? ".text" : function.getSection();
  std::error_code error;
  llvm::raw_fd_ostream output(argv[2], error);
  if (error) return 1;
  output << llvm::json::Value(std::move(sections)) << '\n';
}
