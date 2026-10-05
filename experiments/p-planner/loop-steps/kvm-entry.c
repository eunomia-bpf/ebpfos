// SPDX-License-Identifier: GPL-2.0-only
/* Fixed private-memory fixture; it grants no access to native mm_struct. */
typedef unsigned long long u64;
typedef unsigned int u32;

#ifdef SOURCE_ROOT
extern void set_dumpable(void *, u32);
extern void *ebpfos_function_arg_0(u64 token);
#else
extern void retry(void);
#endif

__attribute__((always_inline, section("raw_tracepoint")))
int ebpfos_function_entry(u64 *ctx)
{
#ifdef SOURCE_ROOT
        set_dumpable(ebpfos_function_arg_0(ctx[11]), ctx[1]);
#else
        retry();
#endif
        return 0;
}
