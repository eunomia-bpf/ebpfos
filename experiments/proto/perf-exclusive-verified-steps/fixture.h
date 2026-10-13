// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_EVENTS 257
#define EVENT_BYTES 1304
#define QUERY_OFFSET 64
#define CONTEXT_OFFSET 1536
#define UNIT_OFFSET 2048
#define OTHER_UNIT_OFFSET 2560
#define EVENTS_OFFSET 4096
#define INPUT_BYTES (EVENTS_OFFSET+MAX_EVENTS*EVENT_BYTES)
#define TRACE_EVENTS 4096
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
