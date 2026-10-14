// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 1024
#define TRACE_EVENTS 128
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define CPU_OFFSET 2048
#define NR_OFFSET 2056
#define CURSOR_FIELD 160
#define LOOP_FIELD 156
#define NEXT_FIELD 164
#define MASK_FIELD 176
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
