// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
struct input {
    uint64_t words[16], start, result[6], left, right;
};
struct input finite_call_input;
extern uint64_t _find_next_bit(const uint64_t *, uint64_t, uint64_t);
extern uint64_t _find_next_zero_bit(const uint64_t *, uint64_t, uint64_t);
__attribute__((noinline)) void fixed_bitmap_calls(struct input *p)
{
    p->result[0] = _find_next_bit(p->words, 63, p->start);
    p->result[1] = _find_next_zero_bit(p->words, 63, p->start);
    p->result[2] = _find_next_bit(p->words, 235, p->start);
    p->result[3] = _find_next_zero_bit(p->words, 235, p->start);
    p->result[4] = _find_next_bit(p->words, 1024, p->start);
    p->result[5] = _find_next_zero_bit(p->words, 1024, p->start);
}
int __attribute__((section("syscall"))) finite_call_entry(void *context)
{
    fixed_bitmap_calls(&finite_call_input);
    return 0;
}
char finite_call_license[] __attribute__((section("license"))) = "GPL";
