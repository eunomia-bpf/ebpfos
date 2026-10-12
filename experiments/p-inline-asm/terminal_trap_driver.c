/* SPDX-License-Identifier: GPL-2.0-only */
/* Same source for the separately executing native and compiled branches. */
#include "terminal_trap_context.h"
#ifdef NATIVE_ORACLE
#define SEC(name)
#else
#define SEC(name) __attribute__((section(name), used))
#endif
SEC("syscall") int terminal_trap_driver(const struct terminal_trap_request *request)
{
 if (request->function & 1) {
  asm volatile("ud2" ::: "memory");
  __builtin_unreachable();
 }
 return 42 + (request->seed & 7);
}
#ifndef NATIVE_ORACLE
char terminal_trap_license[] SEC("license") = "GPL";
#endif
