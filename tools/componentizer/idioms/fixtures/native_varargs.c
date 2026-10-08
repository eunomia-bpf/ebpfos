// SPDX-License-Identifier: GPL-2.0-only
#include <stdarg.h>
typedef unsigned long long u64;
struct input { u64 argument[5], result; };
static __attribute__((noinline))
u64 collect(u64 salt, ...) {
  va_list ap, copy;
  va_start(ap, salt);
  unsigned gp_offset;
  __builtin_memcpy(&gp_offset, ap, sizeof(gp_offset));
  int a = va_arg(ap, int);
  va_copy(copy, ap);
  u64 b = va_arg(ap, u64);
  int c = va_arg(ap, int);
  u64 d = va_arg(ap, u64);
  const u64 *p = va_arg(ap, const u64 *);
  const u64 *q = va_arg(ap, const u64 *);
  u64 result = salt + gp_offset * 8191 + (u64)a * 17 + b * 31 + (u64)c * 67 + d * 127 +
      *p * 257 + (p == q ? 65537 : 8191);
  result ^= va_arg(copy, u64) * 31337;
  va_end(copy);
  va_end(ap);
  va_start(ap, salt);
  result += (u64)va_arg(ap, int) * 65539;
  va_end(ap);
  return result;
}
__attribute__((noinline))
u64 variadic_control(u64 a, u64 b, u64 c, u64 d, u64 e) {
  u64 value = e ^ (a << 32);
  // Sequential calls exercise distinct source-call lifetimes. Values and
  // pointer pointees change between calls so stale/reused packet contents
  // cannot silently give the right answer.
  u64 result = collect(e, (int)a, b, (int)c, d, &value, &value);
  value ^= result;
  result += collect(a, (int)b, c, (int)d, e, &value, &value);
  value += result;
  result ^= collect(b, (int)c, d, (int)e, a, &value, &value);
  value -= result;
  return result + collect(c, (int)d, e, (int)a, b, &value, &value);
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  p->result = variadic_control(p->argument[0], p->argument[1],
      p->argument[2], p->argument[3], p->argument[4]);
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
