// SPDX-License-Identifier: GPL-2.0-only
// Exercise the actual production inventory reader without a compiler pass.
#include "../../tools/componentizer/native_import_names.h"
#include <fstream>
#include <iostream>
int main(int argc, char **argv) {
  std::ifstream input(argv[1]);
  for (const auto &name : ebpfos::readNameList(input)) std::cout << name << '\n';
}
