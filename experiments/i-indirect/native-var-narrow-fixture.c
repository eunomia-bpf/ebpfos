// SPDX-License-Identifier: GPL-2.0-only
// Host metadata fixture: whole-program optimization can narrow this storage.
static unsigned long narrow_large = 1;

__attribute__((noinline)) void select_state(unsigned state)
{
    if (state) {
        narrow_large = 65536;
    }
}

__attribute__((noinline)) unsigned long read_large(void) { return narrow_large; }
__attribute__((noinline)) int read_warned(unsigned state)
{
    static int narrow_warned;
    if (state) narrow_warned = 1;
    return narrow_warned;
}

int main(int argc, char **argv)
{
    (void)argv;
    unsigned state = argc > 1;
    select_state(state);
    return read_large() != (state ? 65536 : 1) || read_warned(state) != state;
}
