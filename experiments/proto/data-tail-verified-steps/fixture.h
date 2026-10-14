// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 1024
#define TRACE_EVENTS 4096
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define TAIL_OFFSET 72
#define DESC_OFFSET 256
#define DATA_OFFSET 2048
#define SCRATCH_OFFSET 192
#define SCRATCH_BYTES 8
#define ID_MASK 0x3fffffffffffffffULL
#define ACTOR_FLAG 1024
#define EXPECT_FLAG 2048
#define DESIRED_FLAG 4096
#define OBSERVED_FLAG 8192
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[8],trace[TRACE_EVENTS][3];};
