// SPDX-License-Identifier: GPL-2.0-only
// Optional F permission materialization; admission remains with the verifier.
#include "type_authority_tables.h"
int main(int argc, char **argv) {
  if (argc != 6) {
    std::cerr << "usage: type-authority TYPES.tsv ORIGINAL.tsv REQUESTS.tsv OUTPUT.tsv TIERS.csv\n";
    return 2;
  }
  try {
    return ebpfos::effects::authority_tables::materialize(argv);
  } catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
