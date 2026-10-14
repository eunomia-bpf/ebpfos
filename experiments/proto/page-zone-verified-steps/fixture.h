// SPDX-License-Identifier: GPL-2.0-only
#ifndef PAGE_ZONE_FIXTURE_H
#define PAGE_ZONE_FIXTURE_H
typedef unsigned long long U64;
typedef unsigned int U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 1024
#define TRACE_EVENTS 512
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define HEAD_OFFSET 1000
#define NEXT_OFFSET 8
#define PRIVATE_OFFSET 40
#define NODE_BASE 3072
#define INITIAL_HEAD 3584
#define ACTOR_FLAG 1024
#define EXPECT_FLAG 2048
#define DESIRED_FLAG 4096
#define OBSERVED_FLAG 8192
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
#endif
