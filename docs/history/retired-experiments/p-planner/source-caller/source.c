// SPDX-License-Identifier: GPL-2.0-only
/* Same C source is compiled natively and to bounded BPF entries. */
#include <linux/types.h>
#include <linux/compiler.h>

u32 p_caller_pc(u64 iterations, u32 seed, u32 salt);
noinline u32 p_caller_pc(u64 iterations, u32 seed, u32 salt)
{
	u64 caller = (unsigned long)__builtin_return_address(0);

	for (u64 i = 0; i < iterations
#ifdef P_LARGE_ITERATORS
	     && i < 25165837
#endif
	     ; i++)
		seed = seed * 1664525U + salt;
	return seed ^ (u32)caller;
}
