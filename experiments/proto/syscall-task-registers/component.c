// SPDX-License-Identifier: GPL-2.0
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "abi.h"
/* Minimal CO-RE record: no copied kernel header or BTF artifact. */
struct pt_regs {
 unsigned long r15, r14, r13, r12, bp, bx, r11, r10, r9, r8;
 unsigned long ax, cx, dx, si, di, orig_ax, ip;
 unsigned short cs;
 unsigned long flags, sp;
 unsigned short ss;
} __attribute__((preserve_access_index));
struct px3_state state;
#ifdef BTF_ENTRY
SEC("tp_btf/sys_enter")
#else
SEC("raw_tp/sys_enter")
#endif
unsigned component(struct bpf_raw_tracepoint_args *ctx)
{
 if (ctx->args[1] != 186 || !state.armed || bpf_get_current_pid_tgid() != state.task) return 0;
 state.armed = 0;
 struct pt_regs *regs;
#if defined(BTF_ENTRY) || defined(RAW_CAST)
 regs = (struct pt_regs *)(unsigned long)ctx->args[0];
#elif defined(SCALAR_TASK)
 regs = (struct pt_regs *)bpf_task_pt_regs((struct task_struct *)(unsigned long)bpf_get_current_task());
#else
 regs = (struct pt_regs *)bpf_task_pt_regs(bpf_get_current_task_btf());
#endif
#ifdef WRITE_REG
 regs->di = 0;
#endif
 state.frame.args[0] = regs->di;
 state.frame.args[1] = regs->si;
 state.frame.args[2] = regs->dx;
 state.frame.args[3] = regs->r10;
 state.frame.args[4] = regs->r8;
 state.frame.args[5] = regs->r9;
 state.frame.orig_ax = regs->orig_ax;
 state.frame.ax = regs->ax;
 state.frame.ip = regs->ip;
 state.frame.sp = regs->sp;
 state.frame.flags = regs->flags;
 state.frame.cs = regs->cs;
 state.frame.ss = regs->ss;
 state.frame.same_frame = (unsigned long)regs == ctx->args[0];
 state.calls++;
 return 0;
}
char component_license[] SEC("license") = "GPL";
