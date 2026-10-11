// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define BUCKETS 256
#define MAX_NODES 2048
#define NODE_WORD 262
#define INPUT_WORDS (NODE_WORD+4*MAX_NODES)
#define TRACE_EVENTS 8192
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
