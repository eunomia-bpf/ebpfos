/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef S_AGGREGATE_RESULT_FIXTURE_H
#define S_AGGREGATE_RESULT_FIXTURE_H
#include <linux/types.h>

/* ABI oracles only; the product contains no knowledge of these types. */
struct s_result_integer {
    struct { __u16 lanes[2]; } nested;
    __u32 number:23, flag:1, reserved:8;
};
union s_result_union { __u64 bits; struct { __u32 lo, hi; } halves; };
struct s_result_small { __u32 number:16, flag:1, reserved:15; };
struct s_result_pointer { void *value; };
struct s_result_unaligned { __u8 tag; __u32 value; } __attribute__((packed));
struct s_result_wide { __u64 first, second; };
struct s_result_integer s_return_integer(__u64);
union s_result_union s_return_union(__u64);
struct s_result_small s_return_small(__u64);
struct s_result_pointer s_return_pointer_record(void *);
struct s_result_unaligned s_return_unaligned(__u64);
struct s_result_wide s_return_wide(__u64);

#endif
