// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 4352
#define TRACE_EVENTS 8192
#define BLOCKS_OFFSET 256
#define PAGES_OFFSET 108
#define PTR_OFFSET 80
#define POP_OFFSET 120
#define MD_OFFSET 20
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
