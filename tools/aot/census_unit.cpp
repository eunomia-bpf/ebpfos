// SPDX-License-Identifier: GPL-2.0-only
// Prepare an already lowered census unit for build-time admission and export.
#include "../componentizer/whole_kernel/trusted_entry.h"
#include "../componentizer/whole_kernel/btf_function_names.h"
#include "../componentizer/debug_linkage.h"
#include "../componentizer/native_import_names.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"

using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 4) {
    errs() << "census-unit LOWERED_BC FUNCTION OUTPUT_BC\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  auto *root = module->getFunction(argv[2]);
  if (!root || root->isDeclaration() || !Triple(module->getTargetTriple()).isBPF())
    return 2;
  // The census has already lowered the body. These changes describe its
  // existing native boundaries; no optimization or source rewrite is run.
  for (Function &function : *module) {
    if (function.isIntrinsic()) continue;
    if (!function.isDeclaration()) {
      function.setSection(".text");
      function.setVisibility(GlobalValue::DefaultVisibility);
      if (&function == root) function.setLinkage(GlobalValue::ExternalLinkage);
      ebpfos::normalizeDebugLinkage(function);
    } else {
      function.setSection(".ksyms");
      function.setDSOLocal(false);
      function.setVisibility(GlobalValue::DefaultVisibility);
      auto name = ebpfos::nativeImportName(*module, function.getName(), function.getFunctionType());
      if (!name) { errs() << "unavailable native import: " << function.getName() << '\n'; return 1; }
      if (*name != function.getName()) ebpfos::renameNativeImport(function, *name);
    }
  }
  wk::appendTrustedEntry(*module, *root, ("component/" + root->getName()).str(), "");
  wk::nameBtfFunctions(*module, true);
  if (verifyModule(*module, &errs())) return 1;
  std::error_code error;
  raw_fd_ostream output(argv[3], error);
  if (error) return 2;
  WriteBitcodeToFile(*module, output);
}
