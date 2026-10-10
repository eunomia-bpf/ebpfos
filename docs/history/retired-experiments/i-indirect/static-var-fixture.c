// SPDX-License-Identifier: GPL-2.0-only
// Metadata diagnostics only; this is not a kernel component.
struct payload { unsigned long first, second; };
struct payload native_global = { 1, 2 };

__attribute__((noinline)) struct payload *get_local(void)
{
    static struct payload local = { 3, 4 };
    return &local;
}

__attribute__((noinline)) struct payload *get_other(void)
{
    static struct payload local = { 5, 6 };
    return &local;
}

__attribute__((noinline)) struct payload *get_ambiguous(void)
{
    static struct payload local = { 7, 8 };
    return &local;
}

// Two distinct ELF names at the same location must not select a short name.
__asm__(".globl static_storage_alias\n"
        ".type static_storage_alias,@object\n"
        ".set static_storage_alias, get_ambiguous.local\n"
        ".size static_storage_alias, 16\n");

__attribute__((noinline)) unsigned long get_shrunk(unsigned int set)
{
    static unsigned long small;
    if (set) small = 1;
    return small;
}

int main(int argc, char **argv)
{
    (void)argv;
    return native_global.first + get_local()->first + get_other()->second +
           get_ambiguous()->first + get_shrunk(argc > 1);
}
