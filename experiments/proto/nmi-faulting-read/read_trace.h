/* SPDX-License-Identifier: GPL-2.0-only */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM nmi_fault_read
#if !defined(NMI_FAULT_READ_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define NMI_FAULT_READ_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(nmi_fault_read,TP_PROTO(u64 address,u64 index,u64 seed),TP_ARGS(address,index,seed));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE read_trace
#include <trace/define_trace.h>
