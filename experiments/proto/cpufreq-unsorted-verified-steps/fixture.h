// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define MAX_ROWS 257
#define TABLE_OFFSET 4096
#define POLICY_OFFSET 64
#define POLICY_TABLE_OFFSET 472 // selected LLVM DataLayout
#define INPUT_WORDS (8192/4)
#define TRACE_EVENTS 4096
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[4],trace[TRACE_EVENTS][3];};
