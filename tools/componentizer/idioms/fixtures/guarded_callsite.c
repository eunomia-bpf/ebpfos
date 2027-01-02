// SPDX-License-Identifier: GPL-2.0-only OR MIT
// A source NULL guard dominates the private callee, which writes its object.
typedef unsigned long word;
struct v_guarded_record { word value, stamp; };
__attribute__((noinline))
static word v_guarded_update(struct v_guarded_record *p, word delta)
{
    word old = p->value;
    p->value += delta;
    p->stamp ^= old * 17;
    return p->value ^ p->stamp;
}
__attribute__((noinline))
word v_guarded_call(struct v_guarded_record *p, word delta)
{
    if (!p)
        return delta ^ 0x13579UL;
    return v_guarded_update(p, delta);
}
__attribute__((noinline,optnone,section("syscall")))
int __v_scalar_driver(word *input)
{
    struct v_guarded_record value = { input[1], input[2] };
    struct v_guarded_record *p = &value;
    if (!(input[0] & 1))
        p = (void *)0;
    input[5] = v_guarded_call(p, input[3]);
    input[3] = value.value;
    input[4] = value.stamp;
    return 0;
}
