/* SPDX-License-Identifier: GPL-2.0-only */
/* Host compiler diagnostics only; the returned addresses are never accessed. */
#include <stdint.h>
#include <stdio.h>
extern void *clamp_ptr(void *, uint64_t);
extern void *native_clamp_ptr(void *, uint64_t);
extern uint64_t clamp_word(uint64_t, uint64_t);
extern uint64_t native_clamp_word(uint64_t, uint64_t);
extern void *clamp_pointer_limit(void *, void *);
extern void *native_clamp_pointer_limit(void *, void *);
extern uint64_t clamp_word_pointer_limit(uint64_t, void *);
extern uint64_t native_clamp_word_pointer_limit(uint64_t, void *);
static unsigned cases;
static int compare(uint64_t input, uint64_t limit)
{
    void *address = (void *)(uintptr_t)input;
    void *ceiling = (void *)(uintptr_t)limit;
    uint64_t expected = input > limit ? limit : input;
    uint64_t left[] = {
        (uintptr_t)clamp_ptr(address, limit), clamp_word(input, limit),
        (uintptr_t)clamp_pointer_limit(address, ceiling),
        clamp_word_pointer_limit(input, ceiling)
    };
    uint64_t right[] = {
        (uintptr_t)native_clamp_ptr(address, limit), native_clamp_word(input, limit),
        (uintptr_t)native_clamp_pointer_limit(address, ceiling),
        native_clamp_word_pointer_limit(input, ceiling)
    };
    for (unsigned i = 0; i < 4; ++i) {
        if (left[i] != expected || right[i] != expected) {
            fprintf(stderr, "clamp mismatch %u %#llx %#llx %#llx %#llx\n", i,
                (unsigned long long)input, (unsigned long long)limit,
                (unsigned long long)left[i], (unsigned long long)right[i]);
            return 1;
        }
        ++cases;
    }
    return 0;
}
static uint64_t random_word(void)
{
    static uint64_t state = UINT64_C(0x98ae34712376fed0);
    state ^= state << 13; state ^= state >> 7; state ^= state << 17;
    return state;
}
int main(void)
{
    static const uint64_t boundaries[] = {
        0, 1, 7, 8, 15, 16, 63, 64, 65, 0xffffffffULL, 0x100000000ULL,
        0x7ffffffff000ULL, 0x7fffffffffffULL, 0x800000000000ULL,
        0x7fffffffffffffffULL, 0x8000000000000000ULL,
        0xffff800000000000ULL, 0xfffffffffffffffeULL, 0xffffffffffffffffULL
    };
    unsigned count = sizeof(boundaries) / sizeof(boundaries[0]);
    for (unsigned i = 0; i < count; ++i)
        for (unsigned j = 0; j < count; ++j)
            if (compare(boundaries[i], boundaries[j])) return 1;
    for (unsigned i = 0; i < 65536; ++i) {
        uint64_t input = random_word();
        uint64_t limit = (i & 1) ? input : random_word();
        if (compare(input, limit)) return 1;
    }
    printf("%u host pointer/word comparisons, zero differences\n", cases);
    return 0;
}
