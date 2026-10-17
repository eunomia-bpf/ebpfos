// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 32768
#define TRACE_EVENTS 32768
#define HEAD_OFFSET 32
#define TABLE_OFFSET 64
#define TEXT_OFFSET 24576
#define QUERY_OFFSET 98304
#define ROW_BYTES 64
#define NEXT_OFFSET 48
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
