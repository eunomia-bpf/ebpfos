// SPDX-License-Identifier: GPL-2.0-only
// Matching-image symbol inventory, not code generation.
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: native-symbols System.map output.tsv\n";
        return 2;
    }
    std::ifstream input(argv[1]);
    std::ofstream output(argv[2]);
    if (!input || !output) return 1;
    std::map<std::string, std::string> symbols;
    std::set<std::string> ambiguous;
    std::string address, kind, name;
    unsigned excluded = 0;
    while (input >> address >> kind >> name) {
        // Absolute assembly constants are not native call or storage targets.
        // Preserve zero-valued storage symbols: they can be per-CPU offsets.
        if (kind.size() != 1 || std::string("tTwWdDbBrRsSvV").find(kind[0]) == std::string::npos) {
            ++excluded;
            continue;
        }
        auto [found, inserted] = symbols.emplace(name, address);
        if (!inserted && found->second != address) ambiguous.insert(name);
    }
    if (!input.eof()) return 1;
    for (const auto &[symbol, value] : symbols)
        if (!ambiguous.count(symbol)) output << symbol << '\t' << value << '\n';
    if (!output) return 1;
    std::cerr << "native_symbols unique=" << symbols.size() - ambiguous.size()
              << " ambiguous=" << ambiguous.size() << " non_storage=" << excluded << '\n';
    for (const auto &symbol : ambiguous)
        std::cerr << "native_symbol_unavailable " << symbol << '\n';
    return 0;
}
