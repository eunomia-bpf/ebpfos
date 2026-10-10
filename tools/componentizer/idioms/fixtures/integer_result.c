// SPDX-License-Identifier: GPL-2.0-only
// Multiword integer results, including a call that also needs scalar packets.
typedef unsigned long long u64;
struct pair { u64 low, high; };
struct input { u64 argument[5], result; };
static u64 configured;
__attribute__((noinline)) void integer_configure(u64 seed) { configured = seed; }
__attribute__((noinline)) struct pair integer_seed(u64 value) {
  return (struct pair){value ^ configured, (value << 13) | (value >> 51)};
}
__attribute__((noinline)) struct pair integer_combine(struct pair a, struct pair b,
                                                     u64 factor, unsigned char bias) {
  configured += bias;
  return (struct pair){a.low + b.high * factor + configured,
                      a.high ^ b.low ^ configured};
}
__attribute__((noinline)) u64 integer_observe(void) { return configured; }
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  integer_configure(p->argument[2] ^ p->argument[4]);
  struct pair a = integer_seed(p->argument[0]);
  struct pair b = integer_seed(p->argument[1]);
  struct pair result = integer_combine(a, b, p->argument[3], (unsigned char)p->argument[4]);
  p->argument[3] = result.high;
  p->argument[4] = integer_observe();
  p->result = result.low;
  return 0;
}
