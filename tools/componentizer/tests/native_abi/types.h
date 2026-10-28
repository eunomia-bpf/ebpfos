/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef P_NATIVE_ABI_TYPES_H
#define P_NATIVE_ABI_TYPES_H
typedef unsigned long word;
typedef word (*six_fn)(word, word, word, word, word, word);
struct p_abi_ops { six_fn sum; };
struct abi_state { word input, result; };
struct abi_request { unsigned int fd, reserved; word input, result; };
#define ABI_REQUEST 0x50414249
static inline word abi_expected(word x)
{
 return x*7 + (x+1)*11 + (x^0x55)*13 + (x*3)*17 + (x>>3)*19 +
        (x^0x8a645c3e72b10d9fUL)*23;
}
#endif
