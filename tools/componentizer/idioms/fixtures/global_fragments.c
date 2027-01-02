// SPDX-License-Identifier: GPL-2.0-only OR MIT
// GlobalOpt splits this storage; each export still uses ordinary C values.
typedef unsigned long long u64;
struct record { u64 first; struct { u64 low, high; } nested; u64 last; };
static struct record state;
__attribute__((noinline)) void global_configure(u64 a, u64 b, u64 c, u64 d) {
  state.first = a; state.nested.low = b; state.nested.high = c; state.last = d;
}
__attribute__((noinline)) u64 global_observe(u64 seed) {
  return (state.first + state.nested.low * seed) ^
         (state.nested.high + (state.last << 13) + (state.last >> 51));
}
struct input { u64 argument[5], result; };
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  global_configure(p->argument[0], p->argument[1], p->argument[2], p->argument[3]);
  p->result = global_observe(p->argument[4]);
  p->argument[3] = global_observe(p->argument[0]);
  return 0;
}
