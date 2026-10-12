// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 8192
#define TRACE_EVENTS 256
#define TRACE_CALLS 64
struct Store {U64 frame[128];unsigned char input[INPUT_BYTES],option[INPUT_BYTES];U64 control[8],trace[TRACE_EVENTS],call_count,call_trace[TRACE_CALLS][4];};
