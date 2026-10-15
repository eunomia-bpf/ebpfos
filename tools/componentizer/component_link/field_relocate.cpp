// SPDX-License-Identifier: GPL-2.0-only
// Relocate exact source write declarations between equal native storage
// layouts. This supplies field permissions, never a call ABI or pointer fact.
#include "cpu_relocations.h"
#include <fstream>
#include <iostream>
#include <sstream>

using ebpfos::component_link::Relocations;

int main(int argc, char **argv) {
 bool cpuSymbols = argc == 7 && std::string(argv[6]) == "--percpu-symbols";
 if (argc != 6 && !cpuSymbols) {
  std::cerr << "usage: field-relocate OLD_BTF NEW_BTF INPUT.tsv OUTPUT.tsv TYPES.csv [--percpu-symbols]\n";
  return 2;
 }
 ebpfos::BTF old(argv[1]), next(argv[2]);
 if (!old.data || !next.data) return 3;
 int first = btf__add_btf(old.data, next.data);
 if (first < 1) return 4;
 unsigned delta = first - 1;
 for (auto &[id, tags] : next.storageDeclTags) old.storageDeclTags[id + delta] = tags;
 Relocations relocation(old, next, delta);
 auto before = ebpfos::cpuAreaView(old), after = ebpfos::cpuAreaView(next);
 std::ifstream input(argv[3]); std::ostringstream declarations;
 std::string line;
 if (!input || !std::getline(input, line) ||
     line != "function\tbtf_id\toffset\tsize") return 5;
 declarations << line << '\n';
 while (std::getline(input, line)) {
  std::istringstream fields(line); std::string function, extra;
  unsigned id, offset, size;
  if (!(fields >> function >> id >> offset >> size) || fields >> extra ||
      !size || size > 8) return 5;
  unsigned target = 0;
  if (cpuSymbols && before && after && id == before->type) {
   // Use with the IR image linker: both the address and its exact source
   // write declaration bind to the same named Linux allocation. Moving a
   // neighboring allocation grants no authority over it.
   auto coordinate = ebpfos::component_link::cpuCoordinate(relocation, *before, *after, offset, size);
   if (coordinate) { target = after->type; offset = coordinate->offset; }
  } else target = relocation.type(id);
  if (!target) {
   std::cerr << "no unique equal native storage layout for " << id << ' ' << old.name(id) << '\n';
   return 6;
  }
  auto bytes = btf__resolve_size(next.data, target);
  if (bytes < 0 || uint64_t(offset) + size > uint64_t(bytes)) return 7;
  declarations << function << '\t' << target << '\t' << offset << '\t' << size << '\n';
 }
 // Validate the whole set before opening either output. A refused suffix
 // must never leave a newly emitted authority prefix for a later load.
 if (!input.eof()) return 8;
 std::ofstream output(argv[4]), mapping(argv[5]);
 if (!output || !mapping) return 8;
 output << declarations.str(); mapping << "old_id,new_id\n";
 for (auto [before, after] : relocation.resolved) mapping << before << ',' << after << '\n';
 return input.eof() && output && mapping ? 0 : 8;
}
