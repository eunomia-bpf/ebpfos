// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define HEAD 16
#define MAP_BASE 128
#define MAP_STRIDE 128
#define VIRTUAL_BASE 32768
#define INPUT_BYTES 65536
#define TRACE_EVENTS 2048
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[8],trace[TRACE_EVENTS][3]; };
static inline void put64(struct Store *s,unsigned off,U64 v){__builtin_memcpy(s->input+off,&v,8);}
