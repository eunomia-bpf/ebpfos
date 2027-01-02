// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic aligned private-array read control; all input state uses its exports.
typedef unsigned long long u64;
typedef unsigned array_four[4];
struct input { u64 argument[5], result; };
__attribute__((noinline)) void array_fill(array_four *values, u64 seed) {
  if (!values) return;
  (*values)[0] = (unsigned)seed;
  (*values)[1] = (unsigned)(seed >> 32);
  (*values)[2] = (unsigned)(seed ^ 0x5a5a5a5a);
  (*values)[3] = (unsigned)((seed >> 32) + 65537);
}
__attribute__((noinline)) unsigned array_selected(u64 index, u64 seed) {
  if (index >= 4) return 0;
  array_four values __attribute__((aligned(16)));
  array_fill(&values, seed);
  return values[index];
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  p->result = array_selected(p->argument[0] & 3, p->argument[1]);
  p->argument[3] = array_selected(p->argument[1] & 3, p->argument[2]);
  p->argument[4] = array_selected(p->argument[2] & 3, p->argument[4]);
  return 0;
}
