// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define NAMESPACE_BASE 128
#define NAMESPACE_BYTES 512
#define NS_ID 96
#define STRING_BASE 1024
#define STRING_BYTES 8192
#define INPUT_BYTES 16384
#define TRACE_EVENTS 16384
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[8],trace[TRACE_EVENTS][3]; };
static inline void put64(struct Store *s,unsigned off,U64 v){__builtin_memcpy(s->input+off,&v,8);}
