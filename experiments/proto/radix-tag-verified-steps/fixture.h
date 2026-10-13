// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 16384
#define TRACE_EVENTS 128
#define ROOT 16
#define ROOT_FLAGS 4
#define ROOT_HEAD 8
#define NODE_BASE 1024
#define NODE_STRIDE 576
#define NODE_SLOTS 40
#define NODE_TAGS 552
#define LEAF 15000
#define RETRY_ENTRY 1026ULL
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[2],trace[TRACE_EVENTS][3]; };
static inline void put32(struct Store *s,unsigned offset,U32 value){__builtin_memcpy(s->input+offset,&value,4);}
static inline void put64(struct Store *s,unsigned offset,U64 value){__builtin_memcpy(s->input+offset,&value,8);}
