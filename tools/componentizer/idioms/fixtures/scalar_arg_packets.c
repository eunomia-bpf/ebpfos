// SPDX-License-Identifier: GPL-2.0-only
// Argument-ABI control: mixed scalar widths, with every tail value observable.
typedef unsigned long long u64;
struct input { u64 argument[5], result; };
#ifdef BYVAL_CONTROL
// Compile this variant with the native LLVM ABI, then lower it to BPF.
// Padding is initialized and observed; volatile members expose lost copies.
struct byval_record { volatile u64 head; u64 middle; volatile u64 tail; unsigned char end; };
__attribute__((noinline))
u64 byval_copy(u64 a, int b, u64 c, unsigned d, volatile u64 *out,
    struct byval_record value) {
  *out = a + (u64)b * 17;
  value.head += c;
  value.tail ^= d;
  return value.head + value.middle * 31 + value.tail * 67 +
      value.end * 127 + ((unsigned char *)&value)[sizeof(value) - 1] * 257;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  struct byval_record value;
  __builtin_memset(&value, p->argument[4] & 255, sizeof(value));
  value.head = p->argument[0]; value.middle = p->argument[1];
  value.tail = p->argument[2]; value.end = p->argument[3];
  p->result = byval_copy(p->argument[0], (int)p->argument[1], p->argument[2],
      (unsigned)p->argument[3], &value.head, value);
  p->argument[3] = value.head;
  p->argument[4] = value.tail;
  return 0;
}
#else
__attribute__((noinline))
u64 seven(u64 a, int b, u64 c, unsigned d, signed char e, unsigned short f, u64 g) {
  return a * 0x9e3779b97f4a7c15ULL + (u64)b * 17 + c * 31 +
         (u64)d * 67 + (u64)e * 127 + (u64)f * 257 + g * 65537;
}
// A source pointer result does not change the input-register budget. Exercise
// NULL and encoded error pointers without comparing native/BPF addresses.
__attribute__((noinline))
void *seven_pointer_result(u64 a, int b, u64 c, unsigned d, signed char e,
    unsigned short f, u64 g) {
  u64 bits = a * 0x9e3779b97f4a7c15ULL + (u64)b * 17 + c * 31 +
      (u64)d * 67 + (u64)e * 127 + (u64)f * 257 + g * 65537;
  return bits & 1 ? (void *)0 : (void *)(0ULL - ((bits >> 1) % 4095 + 1));
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  if (p->argument[0] & 128) {
    p->result = (u64)seven_pointer_result(p->argument[0], (int)p->argument[1],
        p->argument[0] ^ p->argument[1], (unsigned)(p->argument[1] >> 32),
        (signed char)p->argument[2], (unsigned short)p->argument[3], p->argument[4]);
    return 0;
  }
  p->result = seven(p->argument[0], (int)p->argument[1],
      p->argument[0] ^ p->argument[1], (unsigned)(p->argument[1] >> 32),
      (signed char)p->argument[2], (unsigned short)p->argument[3], p->argument[4]);
  return 0;
}
#endif
char __v_license[] __attribute__((section("license"), used)) = "GPL";
