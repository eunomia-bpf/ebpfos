// SPDX-License-Identifier: GPL-2.0-only
// Differential enumeration against the original complete-module predicate.
#include "call_sites.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  llvm::LLVMContext context;
  llvm::SMDiagnostic error;
  auto module = llvm::parseIRFile(argv[1], error, context);
  if (!module) { error.print(argv[0], llvm::errs()); return 2; }
  std::map<llvm::Function *, std::set<llvm::CallBase *>> reference;
  size_t instructions = 0, calls = 0, functions = 0, checked = 0;
  for (auto &caller : *module)
    for (auto &instruction : llvm::instructions(caller)) {
      ++instructions;
      if (auto *call = llvm::dyn_cast<llvm::CallBase>(&instruction)) {
        ++calls;
        if (auto *source = llvm::dyn_cast<llvm::Function>(
                call->getCalledOperand()->stripPointerCasts()))
          reference[source].insert(call);
      }
    }
  for (auto &source : *module) {
    ++functions;
    auto sites = ebpfos::native_set::directCallSites(source);
    std::set<llvm::CallBase *> actual(sites.begin(), sites.end());
    if (actual.size() != sites.size() || actual != reference[&source]) {
      llvm::errs() << "call-site mismatch: " << source.getName() << '\n';
      return 1;
    }
    checked += actual.size();
  }
  auto aliases = ebpfos::native_set::definitionAliasTargets(*module);
  if (auto *native = module->getFunction("native"))
    if (!aliases.contains(native) || native->isDeclaration()) return 1;
  // Model an imported source spelling that differs from its native symbol.
  auto *type = llvm::FunctionType::get(llvm::Type::getVoidTy(context), false);
  auto *source = llvm::Function::Create(type, llvm::GlobalValue::InternalLinkage,
                                      "test.source", *module);
  auto *target = llvm::Function::Create(type, llvm::GlobalValue::ExternalLinkage,
                                      "test.native", *module);
  ebpfos::native_set::replaceNativeSource(*source, *target);
  if (module->getFunction("test.source") || llvm::verifyModule(*module, &llvm::errs())) return 1;
  llvm::outs() << "{\"functions\":" << functions
      << ",\"instructions\":" << instructions << ",\"calls\":" << calls
      << ",\"checked_direct_calls\":" << checked
      << ",\"alias_definition_targets\":" << aliases.size()
      << ",\"replacement_valid\":true}\n";
}
