// SPDX-License-Identifier: GPL-2.0
/* Conservative sleep evidence from linked x86 call edges. */
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <string>
#include <vector>

struct Function {
  std::vector<std::string> edges;
  bool indirect = false;
};

static bool sleep_root(const std::string &name)
{
  return name.find("might_sleep") != std::string::npos ||
         name.find("might_resched") != std::string::npos ||
         name == "schedule" || name == "__schedule" ||
         name.find("schedule_timeout") != std::string::npos ||
         name.find("io_schedule") != std::string::npos;
}

static std::string symbol(const std::string &line)
{
  size_t begin = line.find('<'), end = line.find('>', begin);
  if (begin == std::string::npos || end == std::string::npos) return {};
  std::string name = line.substr(begin + 1, end - begin - 1);
  size_t offset = name.find("+0x");
  if (offset != std::string::npos) name.resize(offset);
  return name;
}

int main(int argc, char **argv)
{
  if (argc != 2) {
    std::cerr << "usage: llvm-objdump -d vmlinux | " << argv[0]
              << " bindings.tsv\n";
    return 2;
  }
  std::ifstream input(argv[1]);
  if (!input) return 1;
  std::set<std::string> imports;
  std::string row;
  std::getline(input, row);
  while (std::getline(input, row)) {
    auto first = row.find('\t'), second = row.find('\t', first + 1);
    if (first != std::string::npos && second != std::string::npos)
      imports.insert(row.substr(first + 1, second - first - 1));
  }
  std::map<std::string, Function> graph;
  std::string current;
  while (std::getline(std::cin, row)) {
    if (!row.empty() && row.back() == ':' && row.find(' ') != std::string::npos &&
        row.find('<') != std::string::npos) {
      current = symbol(row);
      graph[current];
      continue;
    }
    if (current.empty()) continue;
    if (row.find("\tcall") == std::string::npos &&
        row.find("\tjmp") == std::string::npos) continue;
    if (row.find('\t') == std::string::npos) continue;
    std::string target = symbol(row);
    if (!target.empty()) {
      if (target != current) graph[current].edges.push_back(target);
    } else if (row.find('*') != std::string::npos) {
      graph[current].indirect = true;
    }
  }
  std::cout << "import\treachable_sleep\tunknown_edge\tsleep_target\n";
  for (const auto &name : imports) {
    bool unknown = false;
    std::string target;
    std::queue<std::string> queue;
    std::set<std::string> seen;
    queue.push(name);
    while (!queue.empty()) {
      std::string here = queue.front();
      queue.pop();
      if (!seen.insert(here).second) continue;
      if (sleep_root(here)) { target = here; break; }
      auto found = graph.find(here);
      if (found == graph.end()) { unknown = true; continue; }
      if (found->second.indirect) unknown = true;
      for (const auto &edge : found->second.edges) queue.push(edge);
    }
    std::cout << name << '\t' << (!target.empty()) << '\t' << unknown
              << '\t' << target << '\n';
  }
}
