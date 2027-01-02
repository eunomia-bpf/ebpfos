// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
extern const char hex_asc[17] __ksym;
extern const char hex_asc_upper[17] __ksym;
#include "readonly_entry_body.h"
#ifdef PROGRAM_ENTRY
SEC("syscall") int program(void *ctx)
{
#if CASE == 0
 return u_readonly_forward(0)[0];
#else
 return u_readonly_result(0)[0];
#endif
}
#else
SEC("component/result") int load_result(__u64 *ctx)
{
 u_readonly_result(ctx[0]);return 0;
}

#if CASE == 0
SEC("component/forward") int load_forward(__u64 *ctx)
{
 u_readonly_forward(ctx[0]);return 0;
}

#endif

#endif
char LICENSE[] SEC("license")="GPL";
