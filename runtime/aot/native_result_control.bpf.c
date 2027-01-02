// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include "native_result_control.h"
#define SEC(name) __attribute__((section(name), used))

__attribute__((noinline))
const unsigned long *choose_result(unsigned n, const unsigned long *p,
                                   const unsigned long *q)
{
  switch (n & 3) {
  case 0: return 0;
  case 1: return p;
  default: return q;
  }
}

__attribute__((noinline))
const unsigned long *cursor_result(unsigned n, const unsigned long *p)
{
  return p + (n & 3);
}

SEC("syscall")
unsigned native_result_case(struct result_context *context)
{
  unsigned n = context->selector;
  const unsigned long *p = n & 4 ? context->data : 0;
  const unsigned long *r = choose_result(n, p, context->data + 1);
  unsigned long offset = r ? (unsigned long)r - (unsigned long)context : 0;
  unsigned value = (offset * 17) ^ (offset >> 3);
  value += r == p ? 7 : 11;
  switch (offset & 15) {
  case 0: value += 19; break;
  case 8: value ^= 31; break;
  default: value *= 3;
  }
  return value + (r ? *r : 0) +
         (cursor_result(n, context->data) - context->data);
}

char result_license[] SEC("license") = "GPL";
