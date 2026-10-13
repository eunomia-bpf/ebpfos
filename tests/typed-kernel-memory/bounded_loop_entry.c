// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long word;
struct state { word stop, reads, delays, prefix, sum, left, right; };
struct input { struct state s; word n, mode, result; };
struct input bounded_input;
extern word bounded_poll(volatile struct state *);
extern word bounded_chunks(volatile struct state *, unsigned);
int __attribute__((section("syscall"))) bounded_entry(void *context)
{
    volatile struct state *s = bounded_input.mode & 2 ? (void *)0 : &bounded_input.s;
    bounded_input.result = bounded_input.mode & 1 ?
        bounded_chunks(s, bounded_input.n) : bounded_poll(s);
    return 0;
}
char bounded_license[] __attribute__((section("license"))) = "GPL";
