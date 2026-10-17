/* SPDX-License-Identifier: GPL-2.0-only */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM two_helper_publication
#if !defined(TWO_HELPER_PUBLICATION_TRACE_H) || defined(TRACE_HEADER_MULTI_READ)
#define TWO_HELPER_PUBLICATION_TRACE_H
#include <linux/tracepoint.h>
DECLARE_TRACE(two_publication,TP_PROTO(u64 seed),TP_ARGS(seed));
#endif
#undef TRACE_INCLUDE_PATH
#define TRACE_INCLUDE_PATH .
#undef TRACE_INCLUDE_FILE
#define TRACE_INCLUDE_FILE publication_trace
#include <trace/define_trace.h>
