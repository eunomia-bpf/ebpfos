// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 256
#define TRACE_EVENTS 512
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define REFCOUNT_OFFSET 24
#define SATURATED 0xc0000000u
#define ACTOR_FLAG 1024
#define EXPECT_FLAG 2048
#define DESIRED_FLAG 4096
#define OBSERVED_FLAG 8192
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
