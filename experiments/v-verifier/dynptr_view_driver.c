// SPDX-License-Identifier: GPL-2.0-only
// Owned input storage and observations; Linux descriptor algorithms are IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
#define NOINLINE __attribute__((noinline))
struct request { unsigned int function, seed; unsigned long long state[40]; };
extern void bpf_dynptr_init(struct bpf_dynptr_kern *, void *, enum bpf_dynptr_type,
                            unsigned int, unsigned int);
extern void bpf_dynptr_set_rdonly(struct bpf_dynptr_kern *);
extern int bpf_dynptr_adjust(const struct bpf_dynptr *, unsigned long long,
                             unsigned long long);
// Exact configured source BPF_CALL wrapper ABI, including unused registers.
extern unsigned long long bpf_dynptr_data(unsigned long long,
    unsigned long long, unsigned long long, unsigned long long, unsigned long long);
_Static_assert(sizeof(struct bpf_dynptr_kern) == 16, "source descriptor layout");
_Static_assert(sizeof(struct bpf_dynptr) == 16, "source public view layout");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern, size) == 8, "source size");
_Static_assert(__builtin_offsetof(struct bpf_dynptr_kern, offset) == 12, "source offset");
static struct { unsigned long long before; unsigned char bytes[64];
                unsigned long long after; } payload;

static NOINLINE void dynptr_fixture(struct request *request) {
  unsigned int seed = request->seed & 1023;
  unsigned int base = seed & 15, size = 64 - base, profile = (seed >> 4) & 15;
  unsigned long long guard = 0x123456789abcdef0ULL ^ seed;
  struct { unsigned long long before; struct bpf_dynptr_kern ptr;
           unsigned long long after; } storage;
  payload.before = payload.after = storage.before = storage.after = guard;
#pragma clang loop unroll(full)
  for (unsigned int i = 0; i < 64; ++i)
    payload.bytes[i] = (unsigned char)(seed * 37 + i * 19 + (seed >> 8));
  void *data = payload.bytes;
  if (seed & 512) { data = 0; base = size = 0; }
  bpf_dynptr_init(&storage.ptr, data, BPF_DYNPTR_TYPE_LOCAL, base, size);
  if (request->function) bpf_dynptr_set_rdonly(&storage.ptr);
  unsigned long long start = 0, end = size, offset = 0, length = 1;
  switch (profile) {
  case 1: start = 1; break;
  case 2: start = size; length = 0; break;
  case 3: end = 0; length = 0; break;
  case 4: start = 2; end = 1; break;
  case 5: end = (unsigned long long)size + 1; break;
  case 6: end = 1ULL << 32; break;
  case 7: start = end = ~0ULL; break;
  case 8: start = ~0ULL; end = 0; break;
  case 9: start = size / 2; break;
  case 10: start = 1; end = 3; offset = 1; break;
  case 11: offset = size; length = 0; break;
  case 12: offset = size; break;
  case 13: offset = 1; length = size; break;
  case 14: offset = 1ULL << 32; break;
  case 15: length = 1ULL << 32; break;
  }
  volatile struct bpf_dynptr_kern *observed = &storage.ptr;
  request->state[0] = observed->size;
  request->state[1] = observed->offset;
  request->state[2] = observed->data == data;
  unsigned char *first = (void *)bpf_dynptr_data((unsigned long long)&storage.ptr,
                                                offset, length, 0, 0);
  request->state[3] = first != 0;
  request->state[4] = first && first == payload.bytes + base + (offset & 127);
  int result = bpf_dynptr_adjust((const struct bpf_dynptr *)&storage.ptr, start, end);
  request->state[5] = (unsigned int)result;
  request->state[6] = observed->size;
  request->state[7] = observed->offset;
  request->state[8] = observed->data == data;
  unsigned char *view = (void *)bpf_dynptr_data((unsigned long long)&storage.ptr,
                                               offset, length, 0, 0);
  request->state[9] = view != 0;
  request->state[10] = view && view == payload.bytes + storage.ptr.offset + (offset & 127);
  unsigned char *byte = (void *)bpf_dynptr_data((unsigned long long)&storage.ptr, 0, 1, 0, 0);
  request->state[11] = byte != 0;
  // The access fixture observes the adjusted one-byte view and the original
  // backing pointer. The identity fixture observes only the backing byte.
  unsigned char *backing = observed->data;
#ifdef DYNPTR_ACCESS
  request->state[12] = byte ? *(volatile unsigned char *)byte : 0;
  request->state[21] = backing ? *(volatile unsigned char *)backing : 0;
#else
  request->state[12] = backing ? *(volatile unsigned char *)backing : 0;
#endif
  request->state[13] = start;
  request->state[14] = end;
  request->state[15] = offset;
  request->state[16] = length;
  request->state[17] = storage.before == guard;
  request->state[18] = storage.after == guard;
  request->state[19] = payload.before == guard;
  request->state[20] = payload.after == guard;
  // Actual byte loads observe the complete backing storage, not inferred flags.
  volatile unsigned char *bytes = payload.bytes;
#pragma clang loop unroll(full)
  for (unsigned int word = 0; word < 8; ++word) {
    unsigned long long value = 0;
#pragma clang loop unroll(full)
    for (unsigned int i = 0; i < 8; ++i)
      value |= (unsigned long long)bytes[word * 8 + i] << (8 * i);
    request->state[24 + word] = value;
  }
}

SEC("syscall") int dynptr_view_driver(struct request *request) {
  dynptr_fixture(request);
  return 0;
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int function = 0; function < 2; ++function)
    for (unsigned int seed = 0; seed < 1024; ++seed) {
      struct request request = {.function = function, .seed = seed};
      printf("CASE %u %u %d\n", function, seed, dynptr_view_driver(&request));
      printf("STATE %u %u", function, seed);
      for (unsigned int word = 0; word < 40; ++word)
        printf(" %016llx", request.state[word]);
      putchar('\n');
    }
  return 0;
}
#endif
