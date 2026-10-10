/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM px3_irq_fault
#if !defined(PX3_IRQ_FAULT_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define PX3_IRQ_FAULT_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(px3_irq_fault,
 TP_PROTO(u64 address, u64 index, u64 kind, u64 phase, u64 depth),
 TP_ARGS(address, index, kind, phase, depth));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE px3_trace
#include <trace/define_trace.h>
