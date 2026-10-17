// SPDX-License-Identifier: GPL-2.0-only
// Read original debug source ownership without changing bodies.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc, char **argv) {
  if (argc != 2) return 2;
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = getLazyIRFileModule(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 1; }
  if (auto error = module->materializeMetadata()) {
    errs() << toString(std::move(error)); return 1;
  }
  for (Function &function : *module) {
    if (function.isDeclaration() && !function.isMaterializable()) continue;
    if (auto error = function.materialize()) {
      errs() << toString(std::move(error)); return 1;
    }
    const auto *scope = function.getSubprogram();
    const auto *unit = scope ? scope->getUnit() : nullptr;
    outs() << formatv("{0}\n", json::Value(json::Object{
      {"kind", "function"}, {"function", function.getName()},
      {"source", scope ? scope->getFilename() : StringRef("<invalid>")},
      {"unit", unit ? unit->getFilename() : StringRef("<invalid>")}}));
  }
}
