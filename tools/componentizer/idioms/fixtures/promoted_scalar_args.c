// SPDX-License-Identifier: GPL-2.0-only
// Ordinary IPA promotes a private record input and removes an unused input.
typedef unsigned long long u64;
struct record { unsigned short value; };
struct input { u64 argument[5], result; };
#ifdef PROMOTED_POINTER_CONTROL
struct payload { u64 value; };
struct pointer_record { unsigned short value; struct payload *link; };
static __attribute__((noinline))
u64 promoted_pointer(const struct pointer_record *p, u64 b, u64 c, u64 d,
    u64 e, u64 f, u64 g) {
  return (u64)p->value * 257 + (p->link ? p->link->value * 131 : 0) +
      b * 17 + c * 31 + d * 67 + e * 127 + f * 8191 + g * 65537;
}
__attribute__((noinline))
u64 record_call(const struct pointer_record *p, u64 b, u64 c, u64 d,
    u64 e, u64 f, u64 g) {
  return promoted_pointer(p, b, c, d, e, f, g);
}
__attribute__((noinline))
u64 abi_control(u64 a, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g) {
  struct payload payload = { a ^ b ^ c ^ d ^ e ^ f ^ g };
  struct pointer_record record = { (unsigned short)a, 0 };
  // Keep a conditional write in this input builder: BPF's pointer/NULL
  // select can otherwise become an unsupported bitwise pointer operation.
  if (a & 1) *(struct payload * volatile *)&record.link = &payload;
  if (a & 2) return record_call(&record, b, c, d, e, f, g);
  return promoted_pointer(&record, b, c, d, e, f, g);
}
#else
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
#endif
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  p->result = abi_control(p->argument[0], p->argument[1],
      p->argument[0] ^ p->argument[1], p->argument[1] >> 32,
      p->argument[2], p->argument[3], p->argument[4]);
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
