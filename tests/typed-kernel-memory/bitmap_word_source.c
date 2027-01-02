// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Scalar source of the same binary low-bit search retained by assembly lifting.
static __attribute__((always_inline)) inline unsigned first_bit(unsigned word)
{
    unsigned work=word, index=0;
#define SEARCH(step) do { \
    unsigned zero=(work & ((1u << (step))-1)) == 0; \
    work=zero ? work >> (step) : work; \
    index+=zero ? (step) : 0; \
} while (0)
    SEARCH(16);
    SEARCH(8);
    SEARCH(4);
    SEARCH(2);
    SEARCH(1);
#undef SEARCH
    return index;
}
__attribute__((noinline)) unsigned long bitmap_word_scan(unsigned long input)
{
    unsigned word=input;
    unsigned long trace=0;
    if (!word)
        return 1UL << 63;
    unsigned bit=first_bit(word);
    do {
        trace=trace*33+bit+1;
        word &= ~(1u << bit);
        bit=first_bit(word);
    } while (word);
    return trace;
}
