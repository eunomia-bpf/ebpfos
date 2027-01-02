// SPDX-License-Identifier: GPL-2.0-only OR MIT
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
struct integer_row { u64 word; unsigned short low, high; unsigned upper; };
static struct integer_row integer_records[17];
static u64 bitmap[4];
struct input { u64 argument[5], result; };
__attribute__((noinline)) void record_bitmap_configure(u64 seed) {
  for (unsigned i = 0; i < 4; ++i) bitmap[i] = seed ^ ((u64)i << 47);
}
__attribute__((noinline)) u64 record_mark(unsigned vector) {
  return __atomic_fetch_or(&bitmap[vector >> 6], (u64)1 << (vector & 63), __ATOMIC_SEQ_CST);
}
__attribute__((noinline)) u64 record_bitmap_observe(unsigned vector) {
  return bitmap[vector >> 6];
}
__attribute__((noinline)) void record_row_update(int index, u64 word, unsigned bits) {
  struct integer_row value = {word, (unsigned short)bits,
      (unsigned short)(bits >> 16), (unsigned)(word >> 32)};
  // Native scalarization leaves one row address and constant byte offsets.
  __builtin_memcpy(&integer_records[index], &value, sizeof(value));
}
__attribute__((noinline)) u64 record_row_first(int index) {
  return integer_records[index].word;
}
__attribute__((noinline)) u64 record_row_second(int index) {
  return ((u64)integer_records[index].upper << 32) |
      ((u64)integer_records[index].high << 16) | integer_records[index].low;
}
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
  record_row_update((int)selected, p->argument[0] ^ p->argument[3],
      (unsigned)(p->argument[1] ^ p->argument[4]));
  record_bitmap_configure(p->argument[4]);
  unsigned vector = (unsigned)p->argument[2] % 256;
  u64 old_bitmap = record_mark(vector);
  unsigned char flags = record_selected((int)selected);
  int count = p->argument[0] & 1 ? 0x7fffffff : (int)(p->argument[2] % 18);
  p->result = (unsigned)record_find(count, flags);
  p->argument[3] = ((u64)(unsigned)record_find((int)(p->argument[4] % 18), flags ^ 0x80) << 32) |
      (record_mode((int)selected) << 8) | record_meta((int)selected, p->argument[4] % 5);
  p->argument[2] = old_bitmap;
  p->argument[4] = record_bitmap_observe(vector);
  p->argument[0] = record_row_first((int)selected);
  p->argument[1] = record_row_second((int)selected);
  return 0;
}
