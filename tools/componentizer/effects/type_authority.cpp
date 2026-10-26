// SPDX-License-Identifier: GPL-2.0-only
// Materialize option F for a measured table of requested writes. This is an
// offline candidate builder, not an alternate verifier or a code generator.
#include "type_authority.h"
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <vector>

using Authority = ebpfos::effects::TypeWriteAuthority;
static std::set<Authority::Write> read(const char *path) {
  std::ifstream file(path);
  if (!file) throw std::runtime_error("cannot read write table");
  std::string line;
  if (!std::getline(file, line) || line != "function\tbtf_id\toffset\tsize")
    throw std::runtime_error("invalid write-table header");
  std::set<Authority::Write> rows;
  while (std::getline(file, line)) {
    std::istringstream input(line);
    std::string function, extra;
    uint64_t type, offset, size;
    if (!(input >> function >> type >> offset >> size) || input >> extra ||
        !type || type > UINT32_MAX || offset > UINT32_MAX || !size || size > 8 ||
        offset > UINT32_MAX - size)
      throw std::runtime_error("invalid write-table row");
    rows.emplace(function, unsigned(type), unsigned(offset), unsigned(size));
  }
  if (!file.eof()) throw std::runtime_error("write-table read failed");
  return rows;
}

static Authority::Types writtenTypes(const char *path) {
  std::ifstream file(path);
  if (!file) throw std::runtime_error("cannot read source-written types");
  std::string line;
  if (!std::getline(file, line) ||
      line != "function\tinstruction\tbtf_id\ttype\tsource")
    throw std::runtime_error("invalid source-written-type header");
  Authority::Types result;
  while (std::getline(file, line)) {
    std::vector<std::string> columns;
    size_t start = 0, end;
    while ((end = line.find('\t', start)) != std::string::npos) {
      columns.push_back(line.substr(start, end - start)); start = end + 1;
    }
    columns.push_back(line.substr(start));
    if (columns.size() != 5 || columns[0].empty() || columns[2].empty() ||
        columns[2].find_first_not_of("0123456789") != std::string::npos)
      throw std::runtime_error("invalid source-written-type row");
    unsigned long long id = std::stoull(columns[2]);
    if (id > UINT32_MAX) throw std::runtime_error("source-written type overflows");
    // Explicit unresolved destinations and callee effects have ID zero.
    // They remain unresolved; they supply no type-level authority.
    if (id) result[columns[0]].insert(unsigned(id));
  }
  if (!file.eof()) throw std::runtime_error("source-written-type read failed");
  return result;
}

int main(int argc, char **argv) {
  if (argc != 6) {
    std::cerr << "usage: type-authority TYPES.tsv ORIGINAL.tsv REQUESTS.tsv OUTPUT.tsv TIERS.csv\n";
    return 2;
  }
  try {
    auto original = read(argv[2]), requests = read(argv[3]);
    size_t originalCount = original.size();
    Authority authority(std::move(original), writtenTypes(argv[1]));
    auto rows = authority.supplement(requests);
    std::ofstream output(argv[4]);
    output << "function\tbtf_id\toffset\tsize\n";
    for (const auto &[function, type, offset, size] : rows)
      output << function << '\t' << type << '\t' << offset << '\t' << size << '\n';
    output.close();
    if (!output) throw std::runtime_error("write-table output failed");
    std::set<std::string> affected;
    unsigned eligible = 0;
    for (const auto &row : requests) {
      eligible += authority.authorizes(row);
      if (authority.usesF(row)) affected.insert(std::get<0>(row));
    }
    std::ofstream tiers(argv[5]);
    tiers << "function,option,scope\n";
    for (const auto &function : affected) {
      tiers << '"';
      for (char c : function) { tiers << c; if (c == '"') tiers << c; }
      tiers << "\",F,pre-load authority only; admission unmeasured\n";
    }
    tiers.close();
    if (!tiers) throw std::runtime_error("tier output failed");
    size_t pairs = 0;
    for (const auto &entry : authority.types) pairs += entry.second.size();
    std::cout << "{\"original_rows\":" << originalCount
              << ",\"requested_rows\":" << requests.size()
              << ",\"source_function_type_pairs\":" << pairs
              << ",\"eligible_requests\":" << eligible
              << ",\"added_rows\":" << rows.size() - originalCount
              << ",\"F_functions\":" << affected.size()
              << ",\"verifier_runs\":0}\n";
  } catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
