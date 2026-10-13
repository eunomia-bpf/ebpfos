// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 512
#define TRACE_EVENTS 128
#define DRIVER_OFFSET 64
#define DEVICE_OFFSET 1280
#define STATE_COUNT_OFFSET 1064
#define STATES_OFFSET 24
#define STATE_BYTES 104
#define LATENCY_OFFSET 48
#define FLAGS_OFFSET 64
#define USAGE_OFFSET 48
#define USAGE_BYTES 48
#define TIMER_STOP 4u
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
