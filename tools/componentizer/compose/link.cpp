// SPDX-License-Identifier: GPL-2.0-only
// Link compiled definitions before ordinary BPF codegen; unresolved calls stay unresolved.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <map>
#include <memory>
#include <vector>

using namespace llvm;
static cl::opt<std::string> Root("root", cl::Required);
static cl::list<std::string> Providers("provider", cl::ZeroOrMore);
static cl::opt<std::string> Output("out", cl::Required);
static cl::opt<std::string> Graph("graph", cl::Required);

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  auto read = [&](const std::string &path) {
    auto module = parseIRFile(path, error, context);
    if (!module) error.print(argv[0], errs());
    return module;
  };
  auto root = read(Root);
  if (!root) return 1;
  std::vector<std::unique_ptr<Module>> providers;
  std::map<std::string, std::vector<unsigned>> owners;
  for (const std::string &path : Providers) {
    auto module = read(path);
    if (!module) return 1;
    if (module->getTargetTriple() != root->getTargetTriple() ||
        module->getDataLayout() != root->getDataLayout()) {
      errs() << "incompatible target/layout: " << path << '\n';
      return 1;
    }
    unsigned index = providers.size();
    for (Function &function : *module)
      if (!function.isDeclaration() && !function.hasLocalLinkage())
        owners[function.getName().str()].push_back(index);
    providers.push_back(std::move(module));
  }
  // OnlyNeeded imports definitions demanded by this root, including their
  // data and local helper closure. Revisit providers when an imported body
  // introduces a dependency on a provider earlier in the input list.
  for (;;) {
    Function *needed = nullptr;
    unsigned owner = 0;
    for (Function &function : *root) {
      if (!function.isDeclaration() || function.use_empty()) continue;
      auto found = owners.find(function.getName().str());
      if (found == owners.end()) continue;
      if (found->second.size() != 1) {
        errs() << "ambiguous compiled definition: " << function.getName() << '\n';
        return 1;
      }
      unsigned candidateOwner = found->second.front();
      Function *definition = providers[candidateOwner]->getFunction(function.getName());
      if (function.getFunctionType() != definition->getFunctionType() ||
          function.getCallingConv() != definition->getCallingConv() ||
          function.getAddressSpace() != definition->getAddressSpace()) {
        errs() << "incompatible compiled call ABI: " << function.getName() << '\n';
        return 1;
      }
      // LinkOnlyNeeded can import several demanded definitions at once.
      // Validate every current demand before letting it resolve any of them.
      if (!needed) {
        needed = &function;
        owner = candidateOwner;
      }
    }
    if (!needed) break;
    std::string name = needed->getName().str();
    auto provider = CloneModule(*providers[owner]);
    // A callable provider's bodies are subprograms of the root program.
    for (Function &function : *provider)
      if (!function.isDeclaration()) function.setSection(".text");
    if (Linker::linkModules(*root, std::move(provider), Linker::LinkOnlyNeeded))
      return 1;
    Function *resolved = root->getFunction(name);
    if (!resolved || resolved->isDeclaration()) {
      errs() << "compiled definition was not linked: " << name << '\n';
      return 1;
    }
    errs() << "compiled_import=" << name << " provider=" << Providers[owner] << '\n';
  }
  if (verifyModule(*root, &errs())) return 1;
  std::error_code ec;
  raw_fd_ostream graph(Graph, ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  graph << "caller\tcallee\tkind\n";
  for (Function &caller : *root) {
    if (caller.isDeclaration()) continue;
    for (Instruction &instruction : instructions(caller)) {
      auto *call = dyn_cast<CallBase>(&instruction);
      if (!call) continue;
      auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
      if (callee && callee->isIntrinsic()) continue;
      graph << caller.getName() << '\t';
      if (callee)
        graph << callee->getName() << '\t'
              << (callee->isDeclaration() ? "import_boundary" : "compiled_direct");
      else
        graph << "?\tindirect_or_machine";
      graph << '\n';
    }
  }
  raw_fd_ostream output(Output, ec, sys::fs::OF_None);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  WriteBitcodeToFile(*root, output);
}
