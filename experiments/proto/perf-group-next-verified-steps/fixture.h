// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_NODES 255
#define NODE_WORD 2
#define NODE_WORDS 163
#define RB_WORD 6
#define CONTEXT_WORD (NODE_WORD+NODE_WORDS*MAX_NODES)
#define CONTEXT_WORDS 14
#define PMU_WORD (CONTEXT_WORD+CONTEXT_WORDS*MAX_NODES)
#define PMU_WORDS 40
#define INPUT_WORDS (PMU_WORD+PMU_WORDS*6)
#define TRACE_EVENTS 128
// Original configured event/context/PMU sizes are 1304/112/320 bytes.
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
