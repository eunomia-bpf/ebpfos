// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
struct px3_output output;
SEC("raw_tp/px3_user_store_context_tp")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 __u64 bytes[2] = {0xa7a6a5a4a3a2a1a0ULL, 0xafaeadacabaaa9a8ULL};
 output.task = bpf_get_current_pid_tgid();
 output.status = bpf_probe_write_user((void *)(unsigned long)ctx->args[0], bytes, sizeof(bytes));
 output.calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
