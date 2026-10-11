/* SPDX-License-Identifier: GPL-2.0 */
#ifndef PX3_NMI_CONTEXT_ABI
#define PX3_NMI_CONTEXT_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define PX3_CALLS 64
struct px3_cell {__u64 calls,local_errors,pid_errors,cpu_errors,last_ns,last_pid,last_cpu;};
struct px3_stats {struct px3_cell cpu[4];};
struct px3_request {__u32 mode,cpu,pid,pad;__u64 fires,delivered,timeouts,not_nmi,irq_enabled,missing_regs,changed_state,elapsed_ns;struct px3_cell native;};
#define PX3_RUN _IOWR('p',0x71,struct px3_request)
#endif
