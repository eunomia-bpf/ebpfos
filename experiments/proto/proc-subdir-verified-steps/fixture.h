// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_BYTES 131072
#define TRACE_EVENTS 8192
#define ROW_OFFSET 256
#define ROW_BYTES 256
#define TEXT_OFFSET 69632
#define QUERY_OFFSET 114688
#define NODE_OFFSET 128
#define NAME_OFFSET 152
#define NAMELEN_OFFSET 163
#define LEFT_OFFSET 144
#define RIGHT_OFFSET 136
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[2], trace[TRACE_EVENTS][3]; };
