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
 unsigned char bytes[32];
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < sizeof(bytes); i++) bytes[i] = 0x55;
#ifdef FIXED
 state.status = bpf_probe_read_user(bytes, 16, (void *)(unsigned long)state.address);
#else
 state.status = bpf_probe_read_user_str(bytes, 16, (void *)(unsigned long)state.address);
#endif
#pragma clang loop unroll(full)
 for (unsigned i = 0; i < sizeof(bytes); i++) state.output[i] = bytes[i];
 state.calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
