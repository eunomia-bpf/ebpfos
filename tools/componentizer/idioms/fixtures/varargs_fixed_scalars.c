// SPDX-License-Identifier: GPL-2.0-only
#include <stdarg.h>
typedef unsigned long long u64;
struct input { u64 argument[5], result; };
static u64 cells[4];
__attribute__((noinline)) void fixed_varargs_configure(u64 a, u64 b, u64 c, u64 d) {
  cells[0] = a; cells[1] = b; cells[2] = c; cells[3] = d;
}
static __attribute__((noinline)) u64 fixed_collect(const u64 *a, const u64 *b,
    int fixed, const u64 *c, const u64 *d, ...) {
  va_list ap, copy;
  va_start(ap, d);
  unsigned offset;
  __builtin_memcpy(&offset, ap, sizeof(offset));
  int first = va_arg(ap, int);
  va_copy(copy, ap);
  u64 second = va_arg(ap, u64);
  int third = va_arg(ap, int);
  u64 fourth = va_arg(ap, u64);
  u64 result = *a + *b * 17 + *c * 31 + *d * 67 + (u64)fixed * 127 +
      offset * 257 + (u64)first * 31337 + second * 65537 + (u64)third * 8191 + fourth;
  result ^= va_arg(copy, u64) * 65539;
  va_end(copy); va_end(ap);
  va_start(ap, d);
  result += (u64)va_arg(ap, int) * 104729;
  va_end(ap);
  return result;
}
__attribute__((noinline)) u64 fixed_variadic_control(u64 a, u64 b, u64 c, u64 d, u64 e) {
  fixed_varargs_configure(a, b, c, d);
  u64 first = fixed_collect(&cells[0], &cells[1], (int)e, &cells[2], &cells[3],
      (int)a, b, (int)c, d);
  fixed_varargs_configure(d ^ first, c, b + first, a);
  return first ^ fixed_collect(&cells[3], &cells[2], (int)a, &cells[1], &cells[0],
      (int)e, d, (int)b, c);
}
__attribute__((section("syscall"), noinline)) int __v_scalar_driver(struct input *p) {
  p->result = fixed_variadic_control(p->argument[0], p->argument[1],
      p->argument[2], p->argument[3], p->argument[4]);
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
