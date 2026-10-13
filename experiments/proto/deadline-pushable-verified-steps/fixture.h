// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define MAX_NODES 63
#define TASK_OFFSET 4096
#define TASK_BYTES 2368
#define TASK_STRIDE 2368
#define RB_OFFSET 960
#define ON_CPU_OFFSET 52
#define MASK_OFFSET 808
#define DEADLINE_OFFSET 504
#define ROOT_OFFSET 2096
#define LEFTMOST_OFFSET 2104
#define INPUT_WORDS ((TASK_OFFSET+TASK_STRIDE*MAX_NODES)/4)
#define TRACE_EVENTS 2048
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
