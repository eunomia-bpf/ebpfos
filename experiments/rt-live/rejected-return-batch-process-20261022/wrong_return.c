// SPDX-License-Identifier: GPL-2.0-only
/* Negative publication fixture only: never selected or called as a syscall. */
const volatile unsigned long fixture_input = 1;
__attribute__((noinline)) unsigned int __x64_sys_getgroups(unsigned long input)
{
    return (input * 17 + 3) ^ (input >> 2);
}
__attribute__((section("syscall"),used)) int control_loader(void *context)
{
    (void)context;
    return __x64_sys_getgroups(fixture_input & 63);
}
char LICENSE[] __attribute__((section("license"),used)) = "GPL";
