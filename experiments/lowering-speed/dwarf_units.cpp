// SPDX-License-Identifier: GPL-2.0-only
// Count an image's DWARF compile units and line-table files by whether the
// line table carries MD5 checksums (the source-static identity kinds).
// usage: dwarf_units IMAGE
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  auto object = object::ObjectFile::createObjectFile(argv[1]);
  if (!object) { consumeError(object.takeError()); return 3; }
  auto context = DWARFContext::create(*object->getBinary());
  unsigned units = 0, tables = 0;
  std::map<std::pair<unsigned, bool>, std::pair<unsigned, uint64_t>> kinds;
  std::map<std::string, unsigned> producers;
  for (auto &unit : context->compile_units()) {
    ++units;
    auto *line = context->getLineTableForUnit(unit.get());
    if (!line) continue;
    ++tables;
    auto &kind = kinds[{line->Prologue.getVersion(), line->Prologue.ContentTypes.HasMD5}];
    ++kind.first;
    kind.second += line->Prologue.FileNames.size();
    if (!line->Prologue.ContentTypes.HasMD5) {
      auto producer = dwarf::toString(unit->getUnitDIE().find(dwarf::DW_AT_producer), "?");
      ++producers[std::string(StringRef(producer).take_front(40))];
    }
  }
  outs() << "units " << units << " with line tables " << tables << '\n';
  for (auto &[key, value] : kinds)
    outs() << "version " << key.first << " md5 " << key.second << ": units " << value.first
           << " files " << value.second << '\n';
  for (auto &[producer, count] : producers) outs() << "no-md5 producer " << count << " " << producer << '\n';
  return 0;
}
