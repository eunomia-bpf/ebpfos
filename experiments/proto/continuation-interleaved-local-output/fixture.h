// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 1024
#define TRACE_EVENTS 256
#define STORE_EVENTS 8
struct Output {U64 value;};
struct CallData {
 U64 frame[64];unsigned char input[INPUT_BYTES];U64 controls[8],trace[TRACE_EVENTS],out_before;
 struct Output output;U64 out_after,store_count,store_events[8][6],call_count,call_events[8][3],local_load_count,local_loads[8][2];
};
struct Store {struct CallData call[2];U64 selected,entry_address;};
