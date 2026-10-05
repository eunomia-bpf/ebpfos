// SPDX-License-Identifier: GPL-2.0-only
// Small bootstrap entry for image-ID discovery before a pass plugin exists.
// The LLVM pass and this entry use the same MC-encoded C++ recipe catalog.
#include "koperation_data.h"

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  koperation_data::emitBtfBindings(argv[1]);
  return 0;
}
