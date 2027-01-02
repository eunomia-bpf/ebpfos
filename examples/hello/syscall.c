// SPDX-License-Identifier: GPL-2.0-only OR MIT
#ifndef HELLO_RESULT
#define HELLO_RESULT 63001
#endif

struct pt_regs;
__attribute__((noinline)) long __x64_sys_getpgid(const struct pt_regs *frame)
{
    return HELLO_RESULT;
}
char LICENSE[] __attribute__((section("license"),used)) = "GPL";
