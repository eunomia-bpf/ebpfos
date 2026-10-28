// SPDX-License-Identifier: GPL-2.0-only
/* Whole native-callable leaves, compiled by the ordinary LLVM backend. */
#ifndef FIRST
#define FIRST 63001
#endif
#ifndef SECOND
#define SECOND 63002
#endif
__attribute__((noinline)) long __x64_sys_getpgid(unsigned long frame) { return FIRST; }
__attribute__((noinline)) long __x64_sys_getsid(unsigned long frame) { return SECOND; }
