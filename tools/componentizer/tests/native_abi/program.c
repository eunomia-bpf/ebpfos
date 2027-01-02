// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "types.h"
struct abi_state state;
extern const struct p_abi_ops *p_abi_operations(void) __ksym;
extern word p_abi_sum6(word, word, word, word, word, word) __ksym;
extern struct abi_pair p_abi_pair(word) __ksym;
__attribute__((noinline)) word compiled_sum6(word a, word b, word c, word d, word e, word f)
{
 return a*7 + b*11 + c*13 + d*17 + e*19 + f*23;
}
__attribute__((noinline)) struct abi_pair compiled_pair(word input)
{
 return abi_pair_expected(input);
}
__attribute__((noinline)) struct abi_pair compiled_bad_pair(word input)
{
 asm volatile("" ::: "memory");
 struct abi_pair result = { input, (word)&state.input };
 return result;
}
SEC("syscall") int direct_pair(void *ctx)
{
 struct abi_pair result = compiled_pair(state.input);
 state.result = result.lo*3 + result.hi*7;
 return 0;
}
SEC("syscall") int native_pair(void *ctx)
{
 struct abi_pair result = p_abi_pair(state.input);
 state.result = result.lo*3 + result.hi*7;
 return 0;
}
SEC("syscall") int indirect_pair(void *ctx)
{
 const struct p_abi_ops *ops = p_abi_operations();
 pair_fn fn = ops->pair;
 if (!fn) return 1;
 struct abi_pair result = fn(state.input);
 state.result = result.lo*3 + result.hi*7;
 return 0;
}
SEC("syscall") int pointer_pair(void *ctx)
{
 struct abi_pair result = compiled_bad_pair(state.input);
 state.result = result.hi;
 return 0;
}
SEC("syscall") int wrong_pair(void *ctx)
{
 const struct p_abi_ops *ops = p_abi_operations();
 pair_fn fn = (pair_fn)ops->one;
 if (!fn) return 1;
 struct abi_pair result = fn(state.input);
 state.result = result.hi;
 return 0;
}
__attribute__((noinline)) struct abi_padded compiled_padded(word input)
{
 struct abi_padded result = { input*31 ^ 0x47d9a206bf351c8eUL };
 return result;
}
SEC("syscall") int direct_padded(void *ctx)
{
 state.result = compiled_padded(state.input).lo;
 return 0;
}
SEC("syscall") int indirect_padded(void *ctx)
{
 const struct p_abi_ops *ops = p_abi_operations();
 struct abi_padded (*fn)(word) = ops->padded;
 if (!fn) return 1;
 state.result = fn(state.input).lo;
 return 0;
}
SEC("syscall") int wrong_padding_pair(void *ctx)
{
 const struct p_abi_ops *ops = p_abi_operations();
 pair_fn fn = (pair_fn)ops->padded;
 if (!fn) return 1;
 state.result = fn(state.input).hi;
 return 0;
}
#define ARGS(x) x, x+1, x^0x55, x*3, x>>3, x^0x8a645c3e72b10d9fUL
SEC("syscall") int direct6(void *ctx)
{
 word x = state.input;
 state.result = compiled_sum6(ARGS(x));
 return 0;
}
SEC("syscall") int native6(void *ctx)
{
 word x = state.input;
 state.result = p_abi_sum6(ARGS(x));
 return 0;
}
SEC("syscall") int indirect6(void *ctx)
{
 const struct p_abi_ops *ops = p_abi_operations();
 six_fn fn = ops->sum;
 word x = state.input;
 if (!fn) return 1;
 state.result = fn(ARGS(x));
 return 0;
}
SEC("syscall") int pointer6(void *ctx)
{
 state.result = compiled_sum6(1, 2, 3, 4, 5, (word)&state.input);
 return 0;
}
SEC("syscall") int indirect_pointer6(void *ctx)
{
 const struct p_abi_ops *ops = p_abi_operations();
 six_fn fn = ops->sum;
 if (!fn) return 1;
 state.result = fn(1, 2, 3, 4, 5, (word)&state.input);
 return 0;
}
SEC("syscall") int uninitialized6(void *ctx)
{
 state.result = 0;
 return 0;
}
char _license[] SEC("license") = "GPL";
