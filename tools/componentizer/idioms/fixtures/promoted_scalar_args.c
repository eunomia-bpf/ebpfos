// SPDX-License-Identifier: GPL-2.0-only
// Ordinary IPA promotes a private record input and removes an unused input.
typedef unsigned long long u64;
struct record { unsigned short value; };
struct input { u64 argument[5], result; };
static __attribute__((noinline))
u64 promoted(const struct record *p, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g) {
  return (u64)p->value * 257 + b * 17 + c * 31 + d * 67 + e * 127 + f * 8191 + g * 65537;
}
static __attribute__((noinline))
u64 removed(u64 a, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g, void *unused) {
  return a * 3 + b * 19 + c * 37 + d * 71 + e * 131 + f * 8209 + g * 65539;
}
__attribute__((noinline))
u64 abi_control(u64 a, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g) {
  struct record p = { (unsigned short)a };
  return promoted(&p, b, c, d, e, f, g) ^ removed(a, b, c, d, e, f, g, 0);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  p->result = abi_control(p->argument[0], p->argument[1],
      p->argument[0] ^ p->argument[1], p->argument[1] >> 32,
      p->argument[2], p->argument[3], p->argument[4]);
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
