// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 41472
#define TRACE_EVENTS 8192
#define NODE_OFFSET 64
#define NODE_BYTES 320
#define FLAGS_OFFSET 264
#define PUBLIC_FLAGS_OFFSET 48
#define UNBINDABLE 2u
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
