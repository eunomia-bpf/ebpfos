// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define BUCKETS 256
#define MAX_NODES 2048
#define FILTER_WORD 8
#define NOTRACE_WORD 14
#define FILTER_BUCKET_WORD 20
#define NOTRACE_BUCKET_WORD (FILTER_BUCKET_WORD+BUCKETS)
#define NODE_WORD (NOTRACE_BUCKET_WORD+BUCKETS)
#define INPUT_WORDS (NODE_WORD+8*MAX_NODES)
#define TRACE_EVENTS 128
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
