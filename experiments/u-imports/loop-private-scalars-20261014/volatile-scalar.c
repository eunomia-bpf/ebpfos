// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long word;
struct state { word stop, reads, delays, prefix, sum, left, right; };
__attribute__((noinline)) word bounded_poll(volatile struct state *s)
{
    if (!s) return 7;
    ++s->prefix;
    unsigned i = 0;
    volatile word scratch;
    // Status is read before the timeout test, including at the final boundary.
    while ((++s->reads, s->delays < s->stop) && i < 10000) {
        ++s->delays;
        scratch = s->sum;
        s->sum = scratch + ((s->delays * 37) ^ s->stop);
        ++i;
    }
    return i == 10000 ? ~0ULL : i;
}
__attribute__((noinline)) word bounded_chunks(volatile struct state *s, unsigned n)
{
    if (!s) return 7;
    ++s->prefix;
    while (n) {
        unsigned chunk = n < 1000 ? n : 1000;
        ++s->delays;
        s->sum += chunk;
        ++s->reads;
        n -= chunk;
    }
    return s->sum;
}
