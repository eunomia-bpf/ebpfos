// SPDX-License-Identifier: GPL-2.0-only
// Generic static-stack allocation control; construction uses compiled exports.
typedef unsigned long word;
struct row { word first, second; };
__attribute__((noinline)) void stack_configure(volatile struct row (*rows)[4], word seed) {
  if (!rows) return;
  for (unsigned i = 0; i < 4; ++i) {
    (*rows)[i].first = seed * (17 + i * 13) + i;
    (*rows)[i].second = seed ^ (0x9731abUL + i * 1009);
  }
}
__attribute__((noinline)) word stack_read(unsigned index, word seed) {
  volatile struct row rows[4];
  stack_configure(&rows, seed);
  return rows[index].first ^ rows[index].second;
}
struct input { word argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *input) {
  unsigned index = (unsigned)(input->argument[0] % 4);
  word seed = input->argument[1] * 1009 + input->argument[2];
  word value = stack_read(index, seed);
  input->argument[3] = stack_read(0, seed);
  input->argument[4] = stack_read(3, seed);
  input->result = value ^ input->argument[3] * 67 ^ input->argument[4] * 109;
  return 0;
}
