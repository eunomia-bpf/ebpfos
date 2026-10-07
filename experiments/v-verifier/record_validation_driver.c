// SPDX-License-Identifier: GPL-2.0-only
// Private record fixtures only; traversal and length decoding are source IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; unsigned long long state[40]; };
// LTO removed the unused CPU argument from the pinned source function.
extern int rb_validate_buffer(struct buffer_data_page *);
struct record_storage {
  struct buffer_data_page page;
  unsigned long long tail[8];
};
_Static_assert(sizeof(struct buffer_data_page) == 16, "source page header");
_Static_assert(__builtin_offsetof(struct record_storage, tail) == 16,
               "source flexible tail");

static __attribute__((noinline)) int validation_fixture(struct request *request) {
  unsigned int seed = request->seed & 1023;
  struct record_storage storage = {};
  storage.page.time_stamp = seed & 512 ? 0xf800000000000000ULL : 0;
  unsigned int commit;
  switch ((seed >> 7) & 3) {
  case 0: commit = 0; break;
  case 1: commit = 4; break;
  case 2: commit = 8; break;
  default: commit = 24; break;
  }
  storage.page.commit.a.counter = commit;
  // All possible record starts have allocated initialized backing bytes.
  // Later records are ordinary eight-byte records with distinct payloads.
  for (unsigned int i = 0; i < 8; ++i) {
    struct ring_buffer_event *event = (void *)&storage.tail[i];
    event->type_len = 1;
    event->time_delta = i + 1;
    event->array[0] = 0x12340000u + i;
  }
  struct ring_buffer_event *event = (void *)&storage.tail[0];
  event->type_len = seed & 31;
  unsigned int delta, length;
  switch ((seed >> 5) & 3) {
  case 0: delta = 0; length = 0; break;
  case 1: delta = 1; length = 4; break;
  case 2: delta = 1u << 26; length = 20; break;
  default: delta = (1u << 27) - 1; length = 64; break;
  }
  event->time_delta = delta;
  event->array[0] = length;
  int result = rb_validate_buffer(&storage.page);
  request->state[0] = storage.page.time_stamp;
  request->state[1] = storage.page.commit.a.counter;
  // Copy representations, including all 64 backing bytes, without hashing.
  __builtin_memcpy(request->state + 2, storage.tail, sizeof(storage.tail));
  return result;
}
SEC("syscall") int record_validation_driver(struct request *request) {
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  return validation_fixture(request);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed = 0; seed < 1024; ++seed) {
    struct request request = {.seed = seed};
    unsigned int result = record_validation_driver(&request);
    printf("CASE 0 %u %u\n", seed, result);
    printf("STATE 0 %u", seed);
    for (unsigned int word = 0; word < 40; ++word)
      printf(" %016llx", request.state[word]);
    putchar('\n');
  }
  return 0;
}
#endif
