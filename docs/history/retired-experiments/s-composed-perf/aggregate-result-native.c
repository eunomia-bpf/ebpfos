// SPDX-License-Identifier: GPL-2.0-only
/* Uninstrumented C definitions used as compiler and native ABI oracles. */
#include <linux/compiler.h>
#include "aggregate-result-fixture.h"
noinline __used struct s_result_integer s_return_integer(__u64 seed)
{
    return (struct s_result_integer){.nested.lanes = {seed, seed >> 17},
        .number = seed >> 31, .flag = seed & 1, .reserved = 0};
}
noinline __used union s_result_union s_return_union(__u64 seed)
{
    return (union s_result_union){.bits = seed ^ (seed >> 23)};
}
noinline __used struct s_result_small s_return_small(__u64 seed)
{
    return (struct s_result_small){.number = seed >> 13, .flag = seed & 1, .reserved = 0};
}
noinline __used struct s_result_wide s_return_wide(__u64 seed)
{
    return (struct s_result_wide){.first = seed, .second = (seed >> 17) ^ (seed * 7)};
}
/* Pointer and packed result shapes for separate frontend ABI diagnostics. */
noinline __used struct s_result_pointer s_return_pointer_record(void *value)
{
    return (struct s_result_pointer){.value = value};
}
noinline __used struct s_result_unaligned s_return_unaligned(__u64 seed)
{
    return (struct s_result_unaligned){.tag = seed, .value = seed >> 8};
}
