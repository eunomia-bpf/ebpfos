/* SPDX-License-Identifier: GPL-2.0-only */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM active_helper_rebind
#if !defined(ACTIVE_HELPER_REBIND_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define ACTIVE_HELPER_REBIND_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(active_rebind,TP_PROTO(u64 seed),TP_ARGS(seed));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE rebind_trace
#include <trace/define_trace.h>
