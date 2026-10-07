// SPDX-License-Identifier: GPL-2.0-only
// Only fixture construction; the Linux body comes from original source IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern int tracefs_d_revalidate(struct inode *, const struct qstr *,
                              struct dentry *, unsigned int);
struct request { unsigned int function, seed; };

static __attribute__((noinline)) int tracefs_fixture(unsigned int seed) {
  struct eventfs_inode event = {};
  struct dentry dentry = {};
  // Vary both the selected bit and neighbouring bits in the same source
  // storage unit. Counts include zero, maxima and high-bit profiles.
  event.is_freed = seed & 1;
  event.is_events = (seed >> 1) & 1;
  unsigned int profile = (seed >> 2) & 7;
  switch (profile) {
  case 0: event.nr_entries = 0; break;
  case 1: event.nr_entries = 1; break;
  case 2: event.nr_entries = 2; break;
  case 3: event.nr_entries = 1u << 29; break;
  case 4: event.nr_entries = (1u << 30) - 1; break;
  case 5: event.nr_entries = 0x15555555; break;
  case 6: event.nr_entries = 0x2aaaaaaa; break;
  default: event.nr_entries = (seed * 0x9e3779b9u) & 0x3fffffff; break;
  }
  event.ino = seed * 0x1234567u;
  if (seed & 32) dentry.d_fsdata = &event;
  // The other arguments are unused in the entire source body. NULL is not
  // a substitute for a dependency: there are no callees or inode/name reads.
  return tracefs_d_revalidate(0, 0, &dentry, seed >> 6);
}
SEC("syscall") int bitfield_closure_driver(const struct request *request) {
  return tracefs_fixture(request->seed & 1023);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed=0; seed<1024; ++seed) {
    struct request request = {0, seed};
    printf("CASE 0 %u %d\n", seed, bitfield_closure_driver(&request));
  }
  return 0;
}
#endif
