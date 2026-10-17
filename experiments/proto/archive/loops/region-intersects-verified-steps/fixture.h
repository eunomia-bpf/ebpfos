// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 4096
#define TRACE_EVENTS 16384
#define RESOURCE_OFFSET 128
#define NODE_WORDS 8
#define MAX_NODES 500
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
struct Store { U64 frame[FRAME_WORDS], input[INPUT_WORDS], control[4], trace[TRACE_EVENTS][3]; };
