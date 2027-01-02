// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic ABI control: distinct immutable addresses occupy the same formal.
typedef unsigned long word;
static volatile word cells[4];
static const word first[8] = {13, 17, 23, 31, 47, 67, 127, 257};
static const word second[8] = {521, 1009, 2017, 4093, 8191, 16381, 32749, 65521};

__attribute__((noinline)) void constant_configure(word seed) {
  for (unsigned i = 0; i < 4; ++i) cells[i] = seed * (17 + i * 13) + i;
}

__attribute__((noinline)) word constant_step(volatile word *a,
    volatile word *b, volatile word *c, volatile word *d,
    const word *table, volatile word *optional, word seed) {
  word value = table[seed & 3];
  if (optional) *optional += seed * 257;
  *a += value + seed * 13;
  *b ^= *a * 17;
  *c += *b * 31;
  *d ^= *c * 47;
  return *a * 67 + *b * 127 + *c * 257 + *d * 521 + value;
}

struct input { word argument[5], result; };
#define CHOICE(name, address) \
  __attribute__((noinline)) word name(volatile word *a, volatile word *b, \
      volatile word *c, volatile word *d, word seed) { \
    return constant_step(a, b, c, d, address, 0, seed); \
  }
CHOICE(constant_first, first)
CHOICE(constant_second, second)
CHOICE(constant_first_offset, first + 2)
CHOICE(constant_second_offset, second + 2)
#undef CHOICE

__attribute__((noinline)) void constant_observe(struct input *input) {
  for (unsigned i = 0; i < 4; ++i) input->argument[i + 1] = cells[i];
}

__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  word seed = input->argument[1] * 1009 + input->argument[2];
  constant_configure(seed);
  volatile word *last = &cells[seed & 4 ? 2 : 3];
  word result;
  switch (input->argument[0] & 3) {
  case 0: result = constant_first(&cells[0], &cells[1], &cells[2], last, seed); break;
  case 1: result = constant_second(&cells[0], &cells[1], &cells[2], last, seed); break;
  case 2: result = constant_first_offset(&cells[0], &cells[1], &cells[2], last, seed); break;
  default: result = constant_second_offset(&cells[0], &cells[1], &cells[2], last, seed); break;
  }
  constant_observe(input);
  input->result = result;
  return 0;
}
