// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>

namespace ebpfos::native_set {
// Run after all generated descriptions have been added and before resolving
// BTF IDs. Generated recursive declarations can otherwise retain duplicate
// encodings of the same named type. Keep ordinary libbpf equivalence rules;
// the runtime still compares the resulting nominal IDs and full prototypes.
// No caller may retain numeric type IDs or a lookup index across this step.
inline int finalizeBtf(btf *image) {
  btf_dedup_opts options{};
  options.sz=sizeof(options);
  return btf__dedup(image,&options);
}
} // namespace ebpfos::native_set
