// SPDX-License-Identifier: GPL-2.0-only
/* Negative entry-type fixture: never selected or called as a Linux callback. */
const volatile unsigned long fixture_input = 1;
__attribute__((noinline)) unsigned int write_null(unsigned long file, unsigned long buffer,
                                               unsigned long count, unsigned long position)
{
    return (file + buffer + position) ^ (count * 17 + 3) ^ (count >> 2);
}
__attribute__((section("syscall"),used)) int control_loader(void *context)
{
    (void)context;
    return write_null(0, 0, fixture_input & 63, 0);
}
char LICENSE[] __attribute__((section("license"),used)) = "GPL";
