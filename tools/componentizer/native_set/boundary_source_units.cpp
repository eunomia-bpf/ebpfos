// SPDX-License-Identifier: GPL-2.0-only
// Locate the original compilation unit of unavailable native code. This is
// source selection only: DWARF never substitutes for a callable BTF prototype.
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFCompileUnit.h"
#include "llvm/DebugInfo/DWARF/DWARFFormValue.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <regex>
using namespace llvm;
int main(int argc, char **argv) {
  if (argc == 4 && StringRef(argv[1]) == "--ir") {
    LLVMContext context; SMDiagnostic error;
    auto module = getLazyIRFileModule(argv[2], error, context);
    if (!module) { error.print(argv[0], errs()); return 1; }
    auto file = MemoryBuffer::getFile(argv[3]); if (!file) return 1;
    auto parsed = json::parse((*file)->getBuffer());
    if (!parsed) { errs() << toString(parsed.takeError()); return 1; }
    auto *root = parsed->getAsObject(); auto *entries = root ? root->getArray("entries") : nullptr;
    if (!entries) return 1;
    std::regex identifier("[A-Za-z_][A-Za-z_0-9]*"); json::Array rows;
    for (auto &value : *entries) {
      auto *entry = value.getAsObject(); if (!entry || entry->getString("status") != "failed") continue;
      auto name = entry->getString("function"); if (!name) return 1;
      json::Object row{{"function", name->str()}};
      auto *body = module->getFunction(*name);
      if (body) if (auto error = body->materialize()) {
        errs() << toString(std::move(error)); return 1;
      }
      auto *scope = body ? body->getSubprogram() : nullptr;
      auto *unit = scope ? scope->getUnit() : nullptr;
      auto original = scope ? scope->getName() : StringRef();
      if (!body || (body->isDeclaration() && !body->isMaterializable()) || !scope || !unit ||
          !scope->getType() || !unit->getFile() || !unit->getFile()->getFilename().ends_with(".c") ||
          !std::regex_match(original.str(), identifier) || original.starts_with("__ebpfos_") || name->starts_with("__ebpfos_"))
        row["reason"] = "no original C body, prototype or compilation unit";
      else {
        row["native_symbol"] = original.str(); row["unit"] = unit->getFile()->getFilename().str();
        row["directory"] = unit->getFile()->getDirectory().str();
        row["status"] = "source candidate";
      }
      rows.push_back(std::move(row));
    }
    outs() << formatv("{0:2}\n", json::Value(std::move(rows))); return 0;
  }
  if (argc != 3) { errs() << "usage: boundary-source-units IMAGE_ELF SELECTION_JSON | --ir SOURCE_IR SELECTION_JSON\n"; return 2; }
  auto image = object::ObjectFile::createObjectFile(argv[1]);
  if (!image) { errs() << toString(image.takeError()); return 1; }
  if (!isa<object::ELFObjectFileBase>(image->getBinary())) {
    errs() << "source selection requires original ELF\n"; return 1;
  }
  auto file = MemoryBuffer::getFile(argv[2]); if (!file) return 1;
  auto parsed = json::parse((*file)->getBuffer());
  if (!parsed) { errs() << toString(parsed.takeError()); return 1; }
  auto *root = parsed->getAsObject(); auto *entries = root ? root->getArray("entries") : nullptr;
  if (!entries) return 1;
  std::map<std::string, std::vector<uint64_t>> addresses;
  for (auto symbol : image->getBinary()->symbols()) {
    auto name = symbol.getName(); auto address = symbol.getAddress(); auto section = symbol.getSection();
    if (!name || !address || !section) {
      if (!name) consumeError(name.takeError()); if (!address) consumeError(address.takeError());
      if (!section) consumeError(section.takeError()); continue;
    }
    if (*section != image->getBinary()->section_end() && (*section)->isText() &&
        object::ELFSymbolRef(symbol).getSize()) addresses[name->str()].push_back(*address);
  }
  auto dwarf = DWARFContext::create(*image->getBinary()); json::Array rows;
  std::regex identifier("[A-Za-z_][A-Za-z_0-9]*");
  for (auto &value : *entries) {
    auto *entry = value.getAsObject(); if (!entry || entry->getString("status") != "failed") continue;
    auto native = entry->getString("native_symbol"); if (!native) return 1;
    json::Object row{{"function", native->str()}};
    auto match = addresses.find(native->str());
    if (!std::regex_match(native->str(), identifier)) row["reason"] = "source alias remains required";
    else if (match == addresses.end() || match->second.size() != 1) row["reason"] = "no unique original code";
    else {
      auto info = dwarf->getDIEsForAddress(match->second.front());
      auto function = info.FunctionDIE;
      const char *name = function ? dwarf::toString(function.findRecursively({dwarf::DW_AT_name}), "") : "";
      const char *unit = info.CompileUnit ? dwarf::toString(info.CompileUnit->getUnitDIE().find(dwarf::DW_AT_name), "") : "";
      if (!function || !info.CompileUnit || *native != name || !StringRef(unit).ends_with(".c"))
        row["reason"] = "no exact original C function/unit identity";
      else {
        row["unit"] = unit;
        row["calling_convention"] = dwarf::toUnsigned(function.findRecursively({dwarf::DW_AT_calling_convention}), dwarf::DW_CC_normal);
        row["status"] = "source candidate";
      }
    }
    rows.push_back(std::move(row));
  }
  outs() << formatv("{0:2}\n", json::Value(std::move(rows)));
}
