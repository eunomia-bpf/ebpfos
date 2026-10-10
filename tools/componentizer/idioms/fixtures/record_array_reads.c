// SPDX-License-Identifier: GPL-2.0-only
// Exact integer fields of a global record array; inputs use its own exports.
typedef unsigned long long u64;
struct row {
  u64 prefix;
  unsigned count;
  unsigned char flags;
  unsigned char mode : 3, meta : 5;
  void *opaque;
};
static struct row records[17];
static u64 configured;
struct input { u64 argument[5], result; };
__attribute__((noinline)) void record_configure(u64 seed) {
  configured = seed;
  for (unsigned i = 0; i < 17; ++i) {
    records[i].count = (unsigned)(seed ^ (seed >> 32)) + i * 1009;
    records[i].flags = (unsigned char)((seed >> (i & 7)) + i * 13);
    records[i].mode = (unsigned char)(seed + i);
    records[i].meta = (unsigned char)((seed >> 3) + i * 7);
  }
}
__attribute__((noinline)) u64 record_selected(int index) {
  return ((u64)records[index].count << 8) | records[index].flags;
}
__attribute__((noinline)) int record_find(int count, unsigned char flags) {
  if (count <= 0) return -1;
#pragma clang loop unroll(disable) vectorize(disable) interleave(disable)
  for (u64 i = 0; i < (unsigned)count; ++i)
    if (records[i].flags == flags) return (int)i;
  return -1;
}
__attribute__((noinline)) u64 record_observe(void) { return configured; }
__attribute__((noinline)) unsigned record_mode(int index) {
  return records[index].mode;
}
__attribute__((noinline)) unsigned record_meta(int index, unsigned bit) {
  return (records[index].meta >> bit) & 1;
}
// Also exercise source-defined early exits when count exceeds the allocation:
// obtain the matching byte through the compiled reader's own export.
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  record_configure(p->argument[0] ^ p->argument[2]);
  unsigned selected = p->argument[1] % 17;
  unsigned char flags = record_selected((int)selected);
  int count = p->argument[0] & 1 ? 0x7fffffff : (int)(p->argument[2] % 18);
  p->result = (unsigned)record_find(count, flags);
  p->argument[3] = ((u64)(unsigned)record_find((int)(p->argument[4] % 18), flags ^ 0x80) << 32) |
      (record_mode((int)selected) << 8) | record_meta((int)selected, p->argument[4] % 5);
  p->argument[4] = record_observe();
  return 0;
}
