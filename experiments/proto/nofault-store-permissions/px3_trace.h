/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM px3_store_permissions
#if !defined(PX3_STORE_PERMISSIONS_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define PX3_STORE_PERMISSIONS_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(px3_store_permissions,
 TP_PROTO(u64 address, u64 writable, u64 kind, u64 phase, u64 depth, u64 expected),
 TP_ARGS(address, writable, kind, phase, depth, expected));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE px3_trace
#include <trace/define_trace.h>
