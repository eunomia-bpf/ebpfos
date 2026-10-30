// SPDX-License-Identifier: GPL-2.0-only
// Read original debug source ownership without changing bodies.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
static StringRef checksum(const DIFile *file) {
  return file && file->getChecksum() ? file->getChecksum()->Value : StringRef();
}
static int read(StringRef path) {
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = getLazyIRFileModule(path, diagnostic, context);
  if (!module) { diagnostic.print("source-reader", errs()); return 1; }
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
      {"kind", "function"}, {"input", path}, {"function", function.getName()},
      {"source", scope ? scope->getFilename() : StringRef("<invalid>")},
      {"unit", unit ? unit->getFilename() : StringRef("<invalid>")},
      {"source_checksum", checksum(scope ? scope->getFile() : nullptr)},
      {"unit_checksum", checksum(unit ? unit->getFile() : nullptr)}}));
  }
  return 0;
}
int main(int argc, char **argv) {
  if (argc < 2) return 2;
  for (int i = 1; i < argc; ++i)
    if (int error = read(argv[i])) return error;
  return 0;
}
