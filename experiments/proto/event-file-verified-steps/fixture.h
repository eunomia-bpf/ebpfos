// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define MAX_NODES 128
#define NODE_BASE 1024
#define NODE_BYTES 1024
#define CALL_OFFSET 128
#define CLASS_OFFSET 256
#define POINT_OFFSET 512
#define TR_EVENTS_OFFSET 352
#define FILE_CALL_OFFSET 16
#define CALL_CLASS_OFFSET 16
#define CALL_NAME_OFFSET 24
#define CALL_FLAGS_OFFSET 88
#define STRING_BASE (NODE_BASE+MAX_NODES*NODE_BYTES)
#define STRING_BYTES 4096
#define INPUT_BYTES (STRING_BASE+8*STRING_BYTES)
#define TRACE_EVENTS 65536
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[8],trace[TRACE_EVENTS][3]; };
static inline void put64(struct Store *s,unsigned off,U64 v){__builtin_memcpy(s->input+off,&v,8);}
static inline void put32(struct Store *s,unsigned off,U32 v){__builtin_memcpy(s->input+off,&v,4);}
