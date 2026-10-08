// SPDX-License-Identifier: GPL-2.0-only
// Address identity needs neither a pointee layout nor dereference permission.
typedef unsigned long word;
typedef word (*callback)(word);
struct opaque;
static word cells[2];

__attribute__((noinline)) static word first_callback(word n) { return n + 17; }
__attribute__((noinline)) static word second_callback(word n) { return n ^ 31; }
__attribute__((noinline)) word v_equal_opaque(const struct opaque *p, const struct opaque *q)
{
    return p == q;
}
__attribute__((noinline)) word v_equal_callback(callback p, callback q)
{
    return p == q;
}
__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    const struct opaque *p = (const struct opaque *)&cells[0];
    const struct opaque *q = (const struct opaque *)&cells[1];
    callback left = first_callback, right = second_callback;
    if (!(input[0] & 1)) p = (void *)0;
    if (!(input[1] & 1)) q = (void *)0;
    else if (input[0] & 2) q = (const struct opaque *)&cells[0];
    if (input[0] & 4) left = (void *)0;
    if (input[1] & 2) right = (void *)0;
    else if (input[0] & 8) right = first_callback;
    // Execute both real bodies so their address constants name emitted code.
    input[2] = first_callback(input[2]);
    input[3] = second_callback(input[3]);
    input[4] = v_equal_opaque(p, q);
    input[5] = v_equal_callback(left, right);
    return 0;
}
