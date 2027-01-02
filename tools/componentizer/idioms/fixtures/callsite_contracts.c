// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Compiler control: a private input backed by a caller's live stack object.
typedef unsigned long word;
struct v_call_record { word value, stamp; };
__attribute__((noinline))
static word v_private_update(struct v_call_record *p, word delta)
{
    word old = p->value;
    p->value += delta;
    p->stamp ^= old * 17;
    return p->value ^ p->stamp;
}
__attribute__((noinline, optnone, section("syscall")))
int __v_scalar_driver(word *input)
{
    struct v_call_record value = { input[0], input[1] };
    word result = v_private_update(&value, input[2]);
    input[3] = value.value;
    input[4] = value.stamp;
    input[5] = result;
    return 0;
}
