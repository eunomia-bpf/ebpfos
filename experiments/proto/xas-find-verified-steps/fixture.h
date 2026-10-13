// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 65536
#define TRACE_EVENTS 8192
#define ROOT 16
#define CURSOR 64
#define NODE_BASE 1024
#define NODE_STRIDE 576
#define PAYLOAD 60000
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[2], trace[TRACE_EVENTS][3]; };
static inline void put64(struct Store *s,unsigned at,U64 value){__builtin_memcpy(s->input+at,&value,8);}
