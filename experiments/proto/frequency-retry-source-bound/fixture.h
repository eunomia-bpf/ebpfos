// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define MAX_ROWS 257
#define TABLE_OFFSET 4096
#define POLICY_OFFSET 64
#define POLICY_TABLE_OFFSET 472
#define POLICY_SORT_OFFSET 480
#define POLICY_EFFICIENT_OFFSET 635
#define POLICY_CACHE_TARGET_OFFSET 644
#define POLICY_CACHE_INDEX_OFFSET 648
#define INPUT_WORDS (8192/4)
#define TRACE_EVENTS 8192
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define CACHE_SENTINEL 0xdeadcafeu
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
