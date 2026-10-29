// SPDX-License-Identifier: GPL-2.0-only
// Resolve absent native imports from the census's already compiled bodies.
#include "../componentizer/native_import_names.h"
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
  std::set<std::string> native, attempted;
  for (std::string name; std::getline(names, name);) native.insert(name);
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  bool progress = true;
  while (progress) {
    progress = false;
    SmallVector<std::string, 16> missing;
    for (Function &function : *module) {
      if (!function.isDeclaration() || function.isIntrinsic() ||
          function.getSection() != ".ksyms") continue;
      auto name = ebpfos::nativeEssentialName(function.getName()).str();
      if (!native.count(name) && !attempted.count(function.getName().str()))
        missing.push_back(function.getName().str());
    }
    for (auto &name : missing) {
      attempted.insert(name);
      auto essential = ebpfos::nativeEssentialName(name);
      auto path = providers->getString(essential);
      if (!path) continue;
      auto source = parseIRFile(*path, diagnostic, context);
      if (!source) { diagnostic.print(argv[0], errs()); return 2; }
      auto *definition = source->getFunction(essential);
      auto *declaration = module->getFunction(name);
      if (!definition || definition->isDeclaration() || !declaration ||
          !declaration->isDeclaration() ||
          definition->getFunctionType() != declaration->getFunctionType() ||
          definition->getCallingConv() != declaration->getCallingConv()) {
        errs() << "source import ABI differs: " << name << '\n';
        continue;
      }
      SmallVector<Function *, 4> callers;
      for (Function &function : *source)
        if (function.getName().starts_with("__wk_load_test")) callers.push_back(&function);
      for (Function *function : callers) {
        if (!function->use_empty()) return 1;
        function->eraseFromParent();
      }
      if (auto *license = source->getNamedGlobal("__wk_license")) {
        if (!license->use_empty()) return 1;
        license->eraseFromParent();
      }
      if (name != essential) definition->setName(name);
      if (Linker::linkModules(*module, std::move(source), Linker::Flags::LinkOnlyNeeded))
        return 1;
      auto *resolved = module->getFunction(name);
      if (!resolved || resolved->isDeclaration()) return 1;
      errs() << "linked census body: " << name << '\n';
      progress = true;
    }
  }
  if (verifyModule(*module, &errs())) return 1;
  std::error_code error;
  raw_fd_ostream output(argv[2], error);
  if (error) return 2;
  WriteBitcodeToFile(*module, output);
}
