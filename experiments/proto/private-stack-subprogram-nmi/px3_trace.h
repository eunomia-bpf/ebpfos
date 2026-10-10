/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM px3_private_nmi
#if !defined(PX3_SUBNMI_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define PX3_SUBNMI_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(px3_subnmi_task, TP_PROTO(u64 seed, u64 kind), TP_ARGS(seed, kind));
DECLARE_TRACE(px3_subnmi_entry, TP_PROTO(u64 seed, u64 kind), TP_ARGS(seed, kind));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE px3_trace
#include <trace/define_trace.h>
