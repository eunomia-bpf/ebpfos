// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define MAX_NODES 127
#define TASK_OFFSET 4096
#define TASK_STRIDE 2368
#define NODE_OFFSET 944
#define HEAD_OFFSET 2024
#define CPU_OFFSET 2664
#define CURRENT_OFFSET 16
#define INPUT_WORDS ((TASK_OFFSET+TASK_STRIDE*MAX_NODES)/4)
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS]; U32 input[INPUT_WORDS]; U64 control[4], trace[TRACE_EVENTS][3]; };
