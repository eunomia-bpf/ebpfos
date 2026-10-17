// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define PROPERTY_BASE 64
#define PROPERTY_BYTES 32
#define MAX_PROPERTIES 128
#define STRING_BASE 8192
#define STRING_BYTES 4096
#define INPUT_BYTES 32768
#define TRACE_EVENTS 32768
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[8],trace[TRACE_EVENTS][3]; };
static inline void put64(struct Store *s,unsigned off,U64 v){__builtin_memcpy(s->input+off,&v,8);}
