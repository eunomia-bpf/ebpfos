// SPDX-License-Identifier: GPL-2.0-only
// Exact integer fields of a global record array; inputs use its own exports.
typedef unsigned long long u64;
struct row { u64 prefix; unsigned count; unsigned char flags; void *opaque; };
static struct row records[17];
static u64 configured;
struct input { u64 argument[5], result; };
__attribute__((noinline)) void record_configure(u64 seed) {
  configured = seed;
  for (unsigned i = 0; i < 17; ++i) {
    records[i].count = (unsigned)(seed ^ (seed >> 32)) + i * 1009;
    records[i].flags = (unsigned char)((seed >> (i & 7)) + i * 13);
  }
}
__attribute__((noinline)) u64 record_selected(int index) {
  return ((u64)records[index].count << 8) | records[index].flags;
}
__attribute__((noinline)) u64 record_observe(void) { return configured; }
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  record_configure(p->argument[0] ^ p->argument[2]);
  p->result = record_selected((int)(p->argument[1] % 17));
  p->argument[3] = record_selected((int)(p->argument[4] % 17));
  p->argument[4] = record_observe();
  return 0;
}
