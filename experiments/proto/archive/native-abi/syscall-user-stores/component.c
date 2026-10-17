// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
struct px3_state state;
SEC("raw_tp/sys_enter")
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 if (ctx->args[1] != 186 || !state.armed || bpf_get_current_pid_tgid() != state.task) return 0;
 state.armed = 0;
#ifdef DIRECT
 *(volatile __u64 *)(unsigned long)state.address = 0xa7a6a5a4a3a2a1a0ULL;
 state.status = 0;
#else
 __u64 words[2] = {0xa7a6a5a4a3a2a1a0ULL, 0xafaeadacabaaa9a8ULL};
 state.status = bpf_probe_write_user((void *)(unsigned long)state.address, words, sizeof(words));
#endif
 state.calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
