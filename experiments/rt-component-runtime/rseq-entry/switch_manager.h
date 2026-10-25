/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_RSEQ_SWITCH_MANAGER_H
#define RT_RSEQ_SWITCH_MANAGER_H
#include "manager.h"
#include "../../../runtime/link/compiled/tracing.h"
extern struct ebpfos_tracing_binding rt_rseq_binding;
struct rt_rseq_switch_request {unsigned operation,fd,type,new_fd,old_fd;int result;};
int rt_rseq_switch_manager(struct rt_rseq_switch_request *);
#endif
