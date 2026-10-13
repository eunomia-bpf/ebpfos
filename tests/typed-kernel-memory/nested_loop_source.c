// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long word;
struct state { word stop, reads, delays, prefix, sum, left, right; };
__attribute__((noinline)) word nested_wide(volatile struct state *s, word n)
{
    if (!s) return 7;
    ++s->prefix;
    word i = 0;
    while ((++s->reads, s->delays < s->stop) && i < n) {
        ++s->delays;
        s->sum += (s->delays * 37) ^ s->stop;
        ++i;
    }
    return i;
}
__attribute__((noinline)) word nested_large(volatile struct state *s)
{
    if (!s) return 7;
    ++s->prefix;
    word i = 0;
    while ((++s->reads, s->delays < s->stop) && i < 8388610) {
        ++s->delays;
        s->sum += (s->delays * 37) ^ s->stop;
        ++i;
    }
    return i;
}
