// SPDX-License-Identifier: GPL-2.0-only
// Retain linker-script zero-filled reservations as ordinary LLVM storage.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <cctype>
#include <map>
#include <set>
#include <sstream>
using namespace llvm;

struct Reservation {
  uint64_t address, size;
  std::string expression;
  object::SectionRef section;
  GlobalVariable *storage = nullptr;
};
struct Symbol {
  uint64_t address, size;
  object::SectionRef section;
};
static bool references(StringRef text, StringRef name) {
  auto word = [](char c) { return std::isalnum(static_cast<unsigned char>(c)) || c == '_' || c == '.' || c == '$'; };
  for (size_t cursor = 0; cursor < text.size();) {
    if (!word(text[cursor])) { ++cursor; continue; }
    size_t begin = cursor++;
    while (cursor < text.size() && word(text[cursor])) ++cursor;
    if (text.slice(begin, cursor) == name) return true;
  }
  return false;
}

int main(int argc, char **argv) {
  if (argc != 6) {
    errs() << "usage: linker-storage INPUT.bc ELF LINKER.map OUTPUT.bc REPORT.json\n";
    return 2;
  }
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 1; }
  if (module->getDataLayout().getPointerSizeInBits() != 64) {
    errs() << "linker storage requires a 64-bit source layout\n"; return 1;
  }
  auto file = object::ObjectFile::createObjectFile(argv[2]);
  if (!file) { errs() << toString(file.takeError()); return 1; }
  auto *elf = dyn_cast<object::ELFObjectFileBase>(file->getBinary());
  if (!elf || (elf->getEType() != ELF::ET_EXEC && elf->getEType() != ELF::ET_DYN)) {
    errs() << "linker storage needs final ELF virtual addresses\n"; return 1;
  }
  std::map<std::string, Symbol> symbols;
  std::set<std::string> ambiguousSymbols;
  std::vector<Symbol> objects;
  for (auto symbol : elf->symbols()) {
    auto name = symbol.getName(); auto address = symbol.getAddress();
    auto section = symbol.getSection();
    if (!name || !address || !section) {
      if (!name) consumeError(name.takeError());
      if (!address) consumeError(address.takeError());
      if (!section) consumeError(section.takeError());
      continue;
    }
    if (*section == elf->section_end()) continue;
    Symbol item{*address, object::ELFSymbolRef(symbol).getSize(), **section};
    objects.push_back(item);
    auto old = symbols.find(name->str());
    if (old != symbols.end() && (old->second.address != item.address || old->second.section != item.section)) {
      ambiguousSymbols.insert(name->str());
    }
    symbols[name->str()] = item;
  }
  std::ifstream map(argv[3]);
  if (!map) { errs() << "cannot read linker map\n"; return 1; }
  std::vector<Reservation> reservations;
  std::map<std::string, std::string> assignments;
  std::string line;
  while (std::getline(map, line)) {
    std::istringstream row(line); std::string vma, lma, size, alignment, tail;
    if (!(row >> vma >> lma >> size >> alignment)) continue;
    std::getline(row, tail); StringRef expression(tail); expression = expression.trim();
    size_t assignment = expression.find(" = ");
    if (assignment != StringRef::npos && expression.take_front(assignment) != ".")
      assignments[expression.take_front(assignment).str()] = expression.drop_front(assignment + 3).str();
    uint64_t address = 0, extent = 0;
    if (!expression.starts_with(". = ") || StringRef(vma).getAsInteger(16, address) ||
        StringRef(size).getAsInteger(16, extent) || !extent || extent > UINT64_MAX - address ||
        extent > APInt::getSignedMaxValue(module->getDataLayout().getIndexSizeInBits(0)).getZExtValue()) continue;
    // Alignment padding is not an independently declared storage owner.
    if (expression.drop_front(4).ltrim().starts_with("ALIGN")) continue;
    // A location-counter increment reserves a source region, unlike an
    // address-shaped symbol or an ELF object copied from a native runtime.
    for (auto section : elf->sections()) {
      auto flags = object::ELFSectionRef(section).getFlags();
      uint64_t start = section.getAddress(), length = section.getSize();
      if (!(flags & ELF::SHF_ALLOC) || !(flags & ELF::SHF_WRITE) || (flags & ELF::SHF_EXECINSTR) ||
          address < start || address - start > length || extent > length - (address - start)) continue;
      bool empty = true;
      for (const auto &symbol : objects) {
        if (symbol.section != section || !symbol.size) continue;
        // Do not turn an existing object (including an overlapping alias)
        // into padding. Its own definition/initializer must be compiled.
        if (symbol.address < address + extent &&
            (symbol.address >= address || symbol.size > address - symbol.address)) empty = false;
      }
      for (auto &global : module->globals()) {
        auto found = symbols.find(global.getName().str());
        if (!global.hasInitializer() || found == symbols.end() || found->second.section != section) continue;
        uint64_t location = found->second.address;
        auto bytes = module->getDataLayout().getTypeAllocSize(global.getValueType());
        if (bytes.isScalable()) { empty = false; continue; }
        if (location < address + extent &&
            (location >= address || bytes.getFixedValue() > address - location)) empty = false;
      }
      if (!empty) continue;
      // Zero file bytes can still have a pending load-time relocation.
      // In final ELF files r_offset is the affected virtual address.
      for (auto relocationSection : elf->sections()) {
        auto target = relocationSection.getRelocatedSection();
        if (!target) { consumeError(target.takeError()); empty = false; break; }
        if (*target != elf->section_end() &&
            object::ELFSectionRef(**target).getType() != ELF::SHT_NULL &&
            !(object::ELFSectionRef(**target).getFlags() & ELF::SHF_ALLOC)) continue;
        for (auto relocation : relocationSection.relocations()) {
          uint64_t location = relocation.getOffset();
          if (location >= address && location - address < extent) empty = false;
        }
      }
      if (!empty) continue;
      auto kind = object::ELFSectionRef(section).getType();
      if (kind != ELF::SHT_NOBITS) {
        if (kind != ELF::SHT_PROGBITS) continue;
        auto contents = section.getContents();
        if (!contents) { consumeError(contents.takeError()); continue; }
        if (address - start > contents->size() || extent > contents->size() - (address - start)) continue;
        for (char byte : contents->substr(address - start, extent)) empty &= byte == 0;
        if (!empty) continue;
      }
      reservations.push_back({address, extent, expression.str(), section});
    }
  }
  json::Array bindings; SmallVector<GlobalVariable *> removed;
  for (auto &global : module->globals()) {
    if (!global.isDeclaration() || global.use_empty() || global.isThreadLocal() || global.getAddressSpace() ||
        !global.getValueType()->isSized()) continue;
    auto found = symbols.find(global.getName().str());
    if (found == symbols.end() || ambiguousSymbols.count(global.getName().str())) continue;
    auto bytes = module->getDataLayout().getTypeAllocSize(global.getValueType());
    if (bytes.isScalable()) continue;
    Reservation *match = nullptr; bool ambiguous = false;
    for (auto &region : reservations) {
      uint64_t address = found->second.address;
      if (found->second.section != region.section || address < region.address ||
          address - region.address > region.size || bytes.getFixedValue() > region.size - (address - region.address) ||
          found->second.size > region.size - (address - region.address)) continue;
      if (match) { ambiguous = true; break; }
      match = &region;
    }
    if (!match || ambiguous) continue;
    uint64_t offset = found->second.address - match->address;
    // A zero-sized section-start declaration does not describe this smaller
    // reservation's owner or the extent of the entire containing section.
    auto assignment = assignments.find(global.getName().str());
    if (!bytes.getFixedValue() && !offset && assignment != assignments.end() &&
        StringRef(assignment->second).trim() == "." && !references(match->expression, global.getName())) continue;
    Align alignment = global.getAlign().value_or(module->getDataLayout().getABITypeAlign(global.getValueType()));
    // The BPF global-data contract provides eight-byte base alignment.
    // An ELF address coincidentally aligned further is not a map guarantee.
    if (alignment.value() > 8 || offset % alignment.value()) continue;
    if (!match->storage) {
      auto *type = ArrayType::get(Type::getInt8Ty(context), match->size);
      match->storage = new GlobalVariable(*module, type, false, GlobalValue::InternalLinkage,
          ConstantAggregateZero::get(type), "linker.storage");
      // These are source bytes in owned storage, not a native address import.
      // Do not assert the original kernel stack's alignment on a BPF map.
      match->storage->setAlignment(alignment);
    }
    if (match->storage->getAlign().value() < alignment) match->storage->setAlignment(alignment);
    auto *view = ConstantExpr::getGetElementPtr(Type::getInt8Ty(context), match->storage,
        ConstantInt::get(Type::getInt64Ty(context), offset), false);
    bindings.push_back(json::Object{{"symbol", global.getName().str()}, {"storage", match->storage->getName().str()},
        {"bytes", int64_t(match->size)}, {"offset", int64_t(offset)}, {"expression", match->expression}});
    global.replaceAllUsesWith(view); removed.push_back(&global);
  }
  for (auto *global : removed) global->eraseFromParent();
  if (verifyModule(*module, &errs())) return 1;
  std::error_code error;
  raw_fd_ostream output(argv[4], error); if (error) { errs() << error.message(); return 1; }
  WriteBitcodeToFile(*module, output);
  raw_fd_ostream report(argv[5], error); if (error) { errs() << error.message(); return 1; }
  report << formatv("{0:2}\n", json::Value(json::Object{{"bindings", std::move(bindings)}}));
}
