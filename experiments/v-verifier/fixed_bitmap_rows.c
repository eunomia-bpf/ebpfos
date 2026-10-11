// SPDX-License-Identifier: GPL-2.0-only
// Generic allocation-bound control; construction uses compiled exports.
typedef unsigned long word;
struct bitmap_row { word map[512]; };
static volatile struct bitmap_row rows[7];
static volatile struct { unsigned prefix[7], tail[7]; } shifts;
__attribute__((noinline)) void bitmap_configure(unsigned row, unsigned bit, word seed) {
  row %= 7;
  unsigned cell = (bit & 32767) >> 6;
  rows[row].map[0] = seed * 17 + 31;
  rows[row].map[511] = seed ^ 0x97c731abUL;
  rows[row].map[cell] = seed * 1009 + bit;
  for (unsigned i = 0; i < 7; ++i) {
    shifts.prefix[i] = (unsigned)(seed + i * 37);
    shifts.tail[i] = (unsigned)(seed ^ (i * 61));
  }
}
__attribute__((noinline)) word bitmap_observe(const volatile struct bitmap_row *row) {
  if (!row) return 0;
  return row->map[0] ^ row->map[511];
}
__attribute__((noinline)) word bitmap_read(unsigned row, unsigned bit) {
  if (bit >= 32768) return 0x13579;
  const volatile struct bitmap_row *selected = &rows[row];
  word value = selected->map[bit >> 6];
  return value ^ bitmap_observe(selected);
}
__attribute__((noinline)) unsigned prefix_read(unsigned index) {
  return shifts.prefix[index];
}
struct input { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned row = (unsigned)(input->argument[0] % 7);
  unsigned bit = (unsigned)((input->argument[1] * 1973 + input->argument[0] * 61) & 65535);
  bitmap_configure(row, bit, input->argument[2]);
  word value = bitmap_read(row, bit);
  word first = bitmap_read(row, 0), last = bitmap_read(row, 32767);
  unsigned prefix = prefix_read(row);
  input->argument[3] = first;
  input->argument[4] = last;
  input->result = value ^ (word)prefix ^ first * 67 ^ last * 109;
  return 0;
}
