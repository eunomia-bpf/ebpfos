// SPDX-License-Identifier: MIT
#include <stdint.h>

int wide_lt(int64_t a, int64_t b, int64_t c) { return (__int128)a * b < c; }
int wide_le(int64_t a, int64_t b, int64_t c) { return (__int128)a * b <= c; }
int wide_gt(int64_t a, int64_t b, int64_t c) { return (__int128)a * b > c; }
int wide_ge(int64_t a, int64_t b, int64_t c) { return (__int128)a * b >= c; }
