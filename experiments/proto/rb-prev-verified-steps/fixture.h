// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 16384
#define TRACE_EVENTS 2048
#define NODE_OFFSET 64
#define NODE_BYTES 24
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[2], trace[TRACE_EVENTS][3]; };
