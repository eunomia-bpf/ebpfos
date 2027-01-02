// SPDX-License-Identifier: GPL-2.0-only OR MIT
// An address is observed as integer fields; exports build all input storage.
typedef unsigned long long u64;
struct observations { unsigned long start, end; void *opaque; };
static struct observations recorded;
static u64 configured;
struct input { u64 argument[5], result; };
__attribute__((noinline)) void address_configure(u64 seed) {
  configured = seed;
  recorded.start = seed ^ 0x1735;
  recorded.end = seed + 0x2846;
  recorded.opaque = (void *)0;
}
__attribute__((noinline)) void address_capture(const void *address, unsigned size,
                                               struct observations *out) {
  out->start = (unsigned long)address;
  out->end = (unsigned long)address + size;
}
__attribute__((noinline)) u64 address_observe(void) {
  return configured ^ recorded.start ^ (recorded.end * 17) ^ (recorded.opaque == (void *)0);
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  address_configure(p->argument[0]);
  address_capture((const void *)(unsigned long)p->argument[1],
                  (unsigned)p->argument[2], &recorded);
  p->result = address_observe();
  p->argument[3] = recorded.start;
  p->argument[4] = recorded.end;
  return 0;
}
