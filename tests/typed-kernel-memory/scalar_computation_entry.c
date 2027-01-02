// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
struct input {
    uint64_t word, other, observed, seen, wide, narrow, loaded, two, opaque, left, right;
};
struct input scalar_input;
extern volatile uint64_t scalar_observed, scalar_seen;
extern uint64_t scalar_wide(uint64_t), scalar_loaded(uint64_t), scalar_opaque(uint64_t);
extern uint32_t scalar_narrow(uint32_t);
extern uint64_t scalar_two_roots(uint64_t, uint64_t);
int __attribute__((section("syscall"))) scalar_entry(void *context)
{
    scalar_observed=scalar_input.observed; scalar_seen=scalar_input.seen;
    scalar_input.wide=scalar_wide(scalar_input.word);
    scalar_input.narrow=scalar_narrow(scalar_input.word);
    scalar_input.loaded=scalar_loaded(scalar_input.word);
    scalar_input.two=scalar_two_roots(scalar_input.word,scalar_input.other);
    scalar_input.opaque=scalar_opaque(scalar_input.word);
    scalar_input.seen=scalar_seen;
    return 0;
}
char scalar_license[] __attribute__((section("license"))) = "GPL";
