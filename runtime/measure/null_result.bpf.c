// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "null_result_body.h"
#ifdef PROGRAM_ENTRY
SEC("syscall") int program(void *ctx)
{
#if CASE == 9
 return u_null_forward(0)[0];
#else
 return u_null_forward(0)==0 && u_null_byte(0)==0 ? 7 : 9;
#endif
}
#else
SEC("component/null-leaf") int load_leaf(__u64 *ctx){u_null_leaf(ctx[0]);return 0;}
SEC("component/null-forward") int load_forward(__u64 *ctx){u_null_forward(ctx[0]);return 0;}
SEC("component/null-byte") int load_byte(__u64 *ctx){u_null_byte(ctx[0]);return 0;}
#endif
char LICENSE[] SEC("license")="GPL";
