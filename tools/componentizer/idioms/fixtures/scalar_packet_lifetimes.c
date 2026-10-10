// SPDX-License-Identifier: GPL-2.0-only
// Generic ABI regression: many sequential packets, branches and nested calls.
typedef unsigned long long u64;
struct input { u64 argument[5], result; };
__attribute__((noinline))
u64 packet_mix(u64 a, int b, u64 c, unsigned d, signed char e,
               unsigned short f, u64 g) {
  return a * 0x9e3779b97f4a7c15ULL + (u64)b * 17 + c * 31 +
         (u64)d * 67 + (u64)e * 127 + (u64)f * 257 + g * 65537;
}
__attribute__((noinline))
u64 packet_nested(u64 a, int b, u64 c, unsigned d, signed char e,
                  unsigned short f, u64 g) {
  return packet_mix(a, b, c, d, e, f, g) ^
         packet_mix(g, b - 1, c ^ a, d + 1, e, f, a);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  u64 result = 0;
#pragma clang loop unroll(full)
  for (unsigned i = 0; i < 24; ++i)
    result ^= packet_nested(p->argument[0] + i, (int)p->argument[1],
        p->argument[2], (unsigned)p->argument[3],
        (signed char)(p->argument[4] >> i),
        (unsigned short)(p->argument[2] + i), p->argument[4] ^ i);
  if (p->argument[0] & 1)
    result += packet_mix(result, (int)p->argument[4], p->argument[1],
        (unsigned)p->argument[2], (signed char)p->argument[3],
        (unsigned short)p->argument[0], p->argument[4]);
  p->result = result;
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
