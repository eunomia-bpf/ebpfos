/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_NATIVE_ABI_TYPES_H
#define P_NATIVE_ABI_TYPES_H
typedef unsigned long word;
typedef word (*six_fn)(word, word, word, word, word, word);
struct abi_pair { word lo, hi; };
typedef struct abi_pair (*pair_fn)(word);
struct abi_padded { word lo; } __attribute__((aligned(16)));
struct p_abi_ops { six_fn sum; pair_fn pair; word (*one)(word);
                  struct abi_padded (*padded)(word); };
struct abi_state { word input, result; };
struct abi_request { unsigned int fd, reserved; word input, result, result2; };
#define ABI_REQUEST 0x50414249
static inline word abi_expected(word x)
{
 return x*7 + (x+1)*11 + (x^0x55)*13 + (x*3)*17 + (x>>3)*19 +
        (x^0x8a645c3e72b10d9fUL)*23;
}
static inline struct abi_pair abi_pair_expected(word x)
{
 struct abi_pair result = { x*0xe567a3b1UL + 0x5d1ac8437f9206ebUL,
                            (x^0xd4e82a90375f61bcUL)*0x93a51f27UL };
 return result;
}
#endif
