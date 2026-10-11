/* SPDX-License-Identifier: GPL-2.0-only */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM compiled_entry_drain
#if !defined(COMPILED_ENTRY_DRAIN_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define COMPILED_ENTRY_DRAIN_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(entry_drain,TP_PROTO(u64 seed,unsigned operation,unsigned pause),TP_ARGS(seed,operation,pause));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE publication_trace
#include <trace/define_trace.h>
