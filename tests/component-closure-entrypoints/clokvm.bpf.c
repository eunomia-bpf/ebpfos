// SPDX-License-Identifier: GPL-2.0
/* One object, two entrypoints, one logical component.
 *
 * `base` is shared.  `nested` calls `base` twice, so entry.two retains a
 * two-level helper chain while entry.one retains only `base`.  An entry that
 * grafted the whole `.text` section would carry `nested` as an unreachable
 * subprogram and be rejected by the verifier, so the two entries must each
 * keep exactly the closure they reach.
 */
typedef unsigned long long __u64;
#define SEC(_n) __attribute__((section(_n), used))

static __attribute__((noinline)) __u64 base(__u64 a) { return a * 3 + 1; }
static __attribute__((noinline)) __u64 nested(__u64 a)
{
	return base(a) + base(a + 1);
}

SEC("syscall/entry.one") int entry_one(void *context)
{
	(void)context;
	return (int)base(5);
}

SEC("syscall/entry.two") int entry_two(void *context)
{
	(void)context;
	return (int)nested(7);
}

char LICENSE[] SEC("license") = "GPL";
