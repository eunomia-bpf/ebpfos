// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_WORDS 128
#define INPUT_BYTES (INPUT_WORDS*8)
#define INPUT_START 8
#define TRACE_EVENTS 256
#define STORE_EVENTS 8
struct Output {U64 value;};
struct Store {U64 frame[128];struct Output input[INPUT_WORDS];U64 controls[8],trace[TRACE_EVENTS];U64 out_before;struct Output output;U64 out_after,store_count,store_events[STORE_EVENTS][4],call_count,call_events[8][4];};
