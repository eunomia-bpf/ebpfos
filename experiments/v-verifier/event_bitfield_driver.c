// SPDX-License-Identifier: GPL-2.0-only
// Fixtures only; both Linux readers are linked from original source IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
extern unsigned int rb_event_length(struct ring_buffer_event *);
extern unsigned int ring_buffer_event_length(struct ring_buffer_event *);
struct request { unsigned int function, seed; };
// The source event header has a flexible tail. This containing allocation
// supplies 268 tail bytes, including a second header after an 8-byte prefix.
struct event_storage {
  struct ring_buffer_event event;
  unsigned int tail[67];
};
_Static_assert(sizeof(struct ring_buffer_event) == 4, "source header layout");
_Static_assert(__builtin_offsetof(struct event_storage, tail) == 4,
               "source flexible-tail layout");

static __attribute__((noinline)) unsigned int event_fixture(
    unsigned int function, unsigned int seed) {
  struct event_storage storage = {};
  unsigned int profile = (seed >> 10) & 7;
  unsigned int length;
  switch (profile) {
  case 0: length = 0; break;
  case 1: length = 4; break;
  case 2: length = 116; break;
  case 3: length = 120; break;
  case 4: length = 124; break;
  case 5: length = 128; break;
  case 6: length = 252; break;
  default: length = 256; break;
  }
  unsigned int delta;
  switch (profile & 3) {
  case 0: delta = 0; break;
  case 1: delta = 1; break;
  case 2: delta = 1u << 26; break;
  default: delta = (1u << 27) - 1; break;
  }
  storage.event.type_len = seed & 31;
  storage.event.time_delta = delta;
  storage.event.array[0] = length;
  struct ring_buffer_event *following = (void *)&storage.tail[1];
  following->type_len = (seed >> 5) & 31;
  following->time_delta = delta;
  following->array[0] = length;
  return function ? ring_buffer_event_length(&storage.event)
                  : rb_event_length(&storage.event);
}
SEC("syscall") int event_bitfield_driver(const struct request *request) {
  return event_fixture(request->function & 1, request->seed & 8191);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function=0; function<2; ++function)
    for (unsigned int seed=0; seed<8192; ++seed) {
      struct request request = {function, seed};
      printf("CASE %u %u %u\n", function, seed,
             (unsigned int)event_bitfield_driver(&request));
    }
  return 0;
}
#endif
