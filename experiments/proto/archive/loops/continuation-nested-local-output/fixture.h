// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 1024
#define TRACE_EVENTS 512
#define STORE_EVENTS 16
struct Output {unsigned value,neighbor;};
struct Word {U64 value;};
struct Store {
 U64 frame[128];unsigned char input[INPUT_BYTES];U64 controls[8],trace[TRACE_EVENTS],out_before;
 struct Output output;U64 out_after,store_count,store_events[STORE_EVENTS][5],call_count,call_events[8][4],load_count,load_events[8][3];
};
