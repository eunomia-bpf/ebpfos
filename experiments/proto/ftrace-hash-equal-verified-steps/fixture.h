// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define BUCKETS 256
#define MAX_NODES 64
#define LEFT_WORD 8
#define RIGHT_WORD 14
#define LEFT_BUCKET_WORD 32
#define RIGHT_BUCKET_WORD (LEFT_BUCKET_WORD+BUCKETS)
#define NODE_WORD (RIGHT_BUCKET_WORD+BUCKETS)
#define INPUT_WORDS (NODE_WORD+2*MAX_NODES*4)
#define TRACE_EVENTS 512
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[2],trace[TRACE_EVENTS][3];};
