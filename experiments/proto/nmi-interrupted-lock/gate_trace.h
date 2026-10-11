/* SPDX-License-Identifier: GPL-2.0-only */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM nmi_interrupted_lock
#if !defined(NMI_INTERRUPTED_LOCK_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define NMI_INTERRUPTED_LOCK_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(nmi_gate_task,TP_PROTO(u64 seed,u64 index),TP_ARGS(seed,index));
DECLARE_TRACE(nmi_gate_entry,TP_PROTO(u64 seed,u64 index,u64 phase),TP_ARGS(seed,index,phase));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE gate_trace
#include <trace/define_trace.h>
