// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define NS_OFFSET 64
#define NR_FIELD 344
#define PENDING_FIELD 348
#define NODE_OFFSET 1024
#define NODE_BYTES 320
#define MAX_NODES 512
#define INPUT_WORDS 41376
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
