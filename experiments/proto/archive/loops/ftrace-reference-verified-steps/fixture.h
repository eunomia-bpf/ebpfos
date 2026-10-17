// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define BUCKETS 256
#define MAX_NODES 257
#define OPS_WORD 8
#define PAIR_WORD 40
#define FILTER_WORD 48
#define NOTRACE_WORD 56
#define FILTER_BUCKET_WORD 64
#define NOTRACE_BUCKET_WORD (FILTER_BUCKET_WORD+BUCKETS)
#define NODE_WORD (NOTRACE_BUCKET_WORD+BUCKETS)
#define INPUT_WORDS (NODE_WORD+2*MAX_NODES*4)
#define INPUT_BYTES (INPUT_WORDS*8)
#define TRACE_EVENTS 2048
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
