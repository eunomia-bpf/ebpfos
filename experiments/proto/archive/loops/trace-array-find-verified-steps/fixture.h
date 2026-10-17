// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_NODES 257
// Selected LLVM and debug layout: trace_array 592 bytes, list at 0, name at 16.
#define NODE_WORD 2
#define NODE_WORDS 74
#define STRING_WORD (NODE_WORD+NODE_WORDS*MAX_NODES)
#define STRING_BYTES 32768
#define QUERY_WORD (STRING_WORD+STRING_BYTES/8)
#define INPUT_WORDS (QUERY_WORD+512)
#define TRACE_EVENTS 32768
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
