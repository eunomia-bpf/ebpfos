/* SPDX-License-Identifier: GPL-2.0-only */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM cross_cpu_frames
#if !defined(CROSS_CPU_FRAMES_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define CROSS_CPU_FRAMES_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(cross_frame_task, TP_PROTO(u64 seed,u64 kind), TP_ARGS(seed,kind));
DECLARE_TRACE(cross_frame_nmi, TP_PROTO(u64 seed,u64 kind), TP_ARGS(seed,kind));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE frames_trace
#include <trace/define_trace.h>
