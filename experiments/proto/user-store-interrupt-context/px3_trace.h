/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM px3_user_store_context
#if !defined(PX3_USER_STORE_CONTEXT_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define PX3_USER_STORE_CONTEXT_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(px3_user_store_context,
 TP_PROTO(u64 address), TP_ARGS(address));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE px3_trace
#include <trace/define_trace.h>
