// SPDX-License-Identifier: GPL-2.0-only
// Input construction and post-state only; both Linux algorithms come from IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#define NOINLINE __attribute__((noinline))
struct request { unsigned int function, seed; unsigned long long state[40]; };
extern void kset_init(struct kset *);
extern void alps_decode_buttons_v3(struct alps_fields *, unsigned char *);
_Static_assert(sizeof(struct kset) == 96, "source kset layout");
_Static_assert(__builtin_offsetof(struct kset, kobj) == 24, "source kobject offset");
_Static_assert(__builtin_offsetof(struct kobject, kref) == 56, "source kref offset");
_Static_assert(sizeof(struct alps_fields) == 40, "source ALPS layout");

#ifndef ALPS_ONLY
static NOINLINE void kset_fixture(struct request *request) {
  struct kset set = {};
  unsigned int seed = request->seed & 1023;
  unsigned char *bytes = (unsigned char *)&set;
  // Only integer storage and padding are filled. Pointer fields start NULL.
  // The four upper bits of the flag storage include the untouched suppression
  // bit and padding. All 256 prior byte patterns are exercised in each bank.
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 8; ++i) {
    bytes[16 + i] = (unsigned char)(seed * 37 + i * 19 + (seed >> 8));
    bytes[80 + i] = (unsigned char)(seed * 53 + i * 23 + (seed >> 8));
  }
  bytes[84] = seed;
  kset_init(&set);  // The closure's own constructor creates both empty lists.
  // Volatile private-RAM byte observations survive optimization. Pointer
  // bytes are observed as exact fixture identities rather than raw addresses.
  volatile unsigned char *observed = bytes;
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 8; ++i) {
    request->state[i] = observed[16 + i];
    request->state[8 + i] = observed[80 + i];
  }
  volatile struct kset *observed_set = &set;
  request->state[20] = observed_set->list.next == &set.list;
  request->state[21] = observed_set->list.prev == &set.list;
  request->state[22] = observed_set->kobj.entry.next == &set.kobj.entry;
  request->state[23] = observed_set->kobj.entry.prev == &set.kobj.entry;
  request->state[24] = observed_set->kobj.name == 0;
  request->state[25] = observed_set->kobj.parent == 0;
  request->state[26] = observed_set->kobj.kset == 0;
  request->state[27] = observed_set->kobj.ktype == 0;
  request->state[28] = observed_set->kobj.sd == 0;
  request->state[29] = observed_set->uevent_ops == 0;
  request->state[30] = seed;
  request->state[31] = seed & 255;
}
#endif

#ifndef KSET_ONLY
static NOINLINE void alps_fixture(struct request *request) {
  struct alps_fields fields;
  unsigned char packet[6];
#ifdef ALPS_ALIASES
  unsigned int seed = request->seed & 8191;
#else
  unsigned int seed = request->seed & 4095;
#endif
  unsigned char *bytes = (unsigned char *)&fields;
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < sizeof(fields); ++i)
    bytes[i] = (unsigned char)(seed * 13 + i * 29 + (seed >> 8));
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < sizeof(packet); ++i)
    packet[i] = (unsigned char)(seed * 7 + i * 31);
  packet[3] = seed & 255;
  // Sixteen prior flag profiles include each untouched low-bit combination,
  // all-one/all-zero updated fields, and alternating old button fields.
  unsigned int profile = seed >> 8;
  bytes[36] = (profile & 3) | ((profile & 4) ? 0x54 : 0) |
                            ((profile & 8) ? 0xa8 : 0);
  unsigned char *input = packet;
#ifdef ALPS_ALIASES
  // A legal unsigned-char view of the same complete object: packet[3]
  // overlaps the updated flag byte. All 256 initial byte values are tested.
  // The source must reread that byte between its six stores.
  if (seed & 4096) { bytes[36] = seed & 255; input = bytes + 33; }
#endif
  alps_decode_buttons_v3(&fields, input);
  volatile unsigned char *observed = bytes;
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < sizeof(fields); ++i)
    request->state[i] = observed[i];
}
#endif

SEC("syscall") int bitfield_update_driver(struct request *request) {
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
#if defined(ALPS_ONLY)
  alps_fixture(request);
#elif defined(KSET_ONLY)
  kset_fixture(request);
#else
  if (request->function == 0) kset_fixture(request);
  else alps_fixture(request);
#endif
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
#if defined(ALPS_ONLY)
  unsigned int functions = 1, first_cases =
#ifdef ALPS_ALIASES
    4352;
#else
    4096;
#endif
#elif defined(KSET_ONLY)
  unsigned int functions = 1, first_cases = 1024;
#else
  unsigned int functions = 2, first_cases = 1024;
#endif
  for (unsigned int function = 0; function < functions; ++function)
    for (unsigned int seed = 0; seed < (function ? 4096 : first_cases); ++seed) {
      struct request request = {.function = function, .seed = seed};
      printf("CASE %u %u %d\n", function, seed, bitfield_update_driver(&request));
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif
