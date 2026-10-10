// SPDX-License-Identifier: GPL-2.0-only
// Host metadata fixture, never a replacement kernel implementation.
struct flexible { unsigned long prefix; unsigned long tail[]; };
struct flexible extended = { 7, { 11, 13 } };
const struct flexible qualified = { 3, { 17 } };
struct fixed { unsigned long prefix, tail[1]; };
struct fixed ordinary = { 5, { 19 } };

int main(void)
{
    return extended.prefix + extended.tail[0] + extended.tail[1] +
           qualified.prefix + qualified.tail[0] + ordinary.prefix +
           ordinary.tail[0] != 75;
}
