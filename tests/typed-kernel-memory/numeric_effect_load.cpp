// SPDX-License-Identifier: GPL-2.0-only
// Compact diagnostic arm of the same libbpf/field-authority loader. The
// verbose arm separately retains the named global-function verdict.
#define main preserved_measurement_main
#include "../../tools/componentizer/whole_kernel/batch_load.cpp"
#undef main
int main(int argc,char **argv) {
  bool retry=false;
  return load_once(argc,argv,8*1024*1024,retry,1);
}
