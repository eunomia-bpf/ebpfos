// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
extern word find_group(const word *, word, word, void *) __asm__("_find_next_bit.group");
struct bitmap_input {
    word n, start, left;
    word data[8192];
    word right, record[32];
};
struct bitmap_input bitmap_input;
int __attribute__((section("syscall"))) bitmap_entry(void *context)
{
    return find_group(bitmap_input.data, bitmap_input.n, bitmap_input.start,
                      bitmap_input.record);
}
char bitmap_license[] __attribute__((section("license"))) = "GPL";
