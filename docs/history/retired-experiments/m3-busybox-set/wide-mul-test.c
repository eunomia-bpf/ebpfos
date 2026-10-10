// SPDX-License-Identifier: MIT
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

int wide_lt(int64_t, int64_t, int64_t);
int wide_le(int64_t, int64_t, int64_t);
int wide_gt(int64_t, int64_t, int64_t);
int wide_ge(int64_t, int64_t, int64_t);

static uint64_t state = UINT64_C(0x9e3779b97f4a7c15);
static uint64_t next(void)
{
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

static int check(int64_t a, int64_t b, int64_t c)
{
    __int128 product = (__int128)a * b;
    int actual[] = {wide_lt(a, b, c), wide_le(a, b, c),
                    wide_gt(a, b, c), wide_ge(a, b, c)};
    int expected[] = {product < c, product <= c,
                      product > c, product >= c};
    for (unsigned i = 0; i < 4; i++)
        if (actual[i] != expected[i]) {
            fprintf(stderr, "mismatch a=%" PRId64 " b=%" PRId64
                    " c=%" PRId64 " predicate=%u\n", a, b, c, i);
            return 1;
        }
    return 0;
}

int main(void)
{
    const int64_t edges[] = {INT64_MIN, INT64_MIN + 1, -1, 0, 1,
                             INT64_MAX - 1, INT64_MAX};
    for (unsigned a = 0; a < 7; a++)
        for (unsigned b = 0; b < 7; b++)
            for (unsigned c = 0; c < 7; c++)
                if (check(edges[a], edges[b], edges[c])) return 1;
    for (unsigned i = 0; i < 100000; i++)
        if (check((int64_t)next(), (int64_t)next(), (int64_t)next())) return 1;
    puts("wide_mul_compare_pass cases=100343 predicates=4");
    return 0;
}
