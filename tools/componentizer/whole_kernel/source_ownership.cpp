// SPDX-License-Identifier: GPL-2.0-only
// Read original debug source ownership without changing bodies.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <set>
using namespace llvm;
static StringRef checksum(const DIFile *file) {
  return file && file->getChecksum() ? file->getChecksum()->Value : StringRef();
}
static int read(StringRef path, bool layouts) {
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
    if (layouts) continue;
    outs() << formatv("{0}\n", json::Value(json::Object{
      {"kind", "function"}, {"input", path}, {"function", function.getName()},
      {"source", scope ? scope->getFilename() : StringRef("<invalid>")},
      {"unit", unit ? unit->getFilename() : StringRef("<invalid>")},
      {"source_checksum", checksum(scope ? scope->getFile() : nullptr)},
      {"unit_checksum", checksum(unit ? unit->getFile() : nullptr)}}));
  }
  if (layouts) {
    DebugInfoFinder finder;
    finder.processModule(*module);
    std::set<std::string> emitted;
    for (auto *type : finder.types()) {
      auto *record = dyn_cast<DICompositeType>(type);
      if (!record || record->isForwardDecl() ||
          (record->getTag() != dwarf::DW_TAG_structure_type &&
           record->getTag() != dwarf::DW_TAG_class_type &&
           record->getTag() != dwarf::DW_TAG_union_type)) continue;
      json::Array members;
      for (auto *element : record->getElements())
        if (auto *member = dyn_cast<DIDerivedType>(element))
          if (member->getTag() == dwarf::DW_TAG_member ||
              member->getTag() == dwarf::DW_TAG_inheritance)
            members.push_back(json::Object{{"name", member->getName()},
                {"tag", int64_t(member->getTag())}, {"offset", int64_t(member->getOffsetInBits())},
                {"size", int64_t(member->getSizeInBits())}});
      json::Object layout{{"name", record->getName()}, {"tag", int64_t(record->getTag())},
          {"file", record->getFilename()}, {"line", int64_t(record->getLine())},
          {"size", int64_t(record->getSizeInBits())}, {"align", int64_t(record->getAlignInBits())},
          {"members", std::move(members)}};
      std::string signature = formatv("{0}", json::Value(std::move(layout))).str();
      if (!emitted.insert(signature).second) continue;
      outs() << formatv("{0}\n", json::Value(json::Object{
          {"kind", "layout"}, {"input", path}, {"layout", signature}}));
    }
  }
  return 0;
}
int main(int argc, char **argv) {
  if (argc < 2) return 2;
  bool layouts = StringRef(argv[1]) == "--layouts";
  if (layouts && argc < 3) return 2;
  for (int i = layouts ? 2 : 1; i < argc; ++i)
    if (int error = read(argv[i], layouts)) return error;
  return 0;
}
