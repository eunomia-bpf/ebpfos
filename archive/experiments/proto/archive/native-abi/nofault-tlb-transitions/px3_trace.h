/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM px3_tlb_transitions
#if !defined(PX3_TLB_TRANSITIONS_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define PX3_TLB_TRANSITIONS_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(px3_tlb_transitions,
 TP_PROTO(u64 address, u64 index, u64 expected, s64 status, u64 depth, u64 rcu),
 TP_ARGS(address, index, expected, status, depth, rcu));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE px3_trace
#include <trace/define_trace.h>
