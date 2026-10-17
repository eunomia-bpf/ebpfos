// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 2048
#define TRACE_EVENTS 2048
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define TEMP_OFFSET 696
#define HEAD_OFFSET 976
#define LOW_OFFSET 2048
#define HIGH_OFFSET 2052
#define NODE_BASE 4096
#define NODE_STRIDE 32
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
