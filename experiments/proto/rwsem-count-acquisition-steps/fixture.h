// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define INPUT_WORDS 256
#define TRACE_EVENTS 512
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define FAIL_MASK 0x8000000000000007ULL
#define ACTOR_FLAG 1024
#define EXPECT_FLAG 2048
#define DESIRED_FLAG 4096
#define OBSERVED_FLAG 8192
struct Store{U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[4],trace[TRACE_EVENTS][3];};
static inline U64 staged(U64 expected,unsigned stage,unsigned failures,unsigned style){U64 value=style==3?expected^0x4000000000000100ULL:(((U64)stage+1)*0x100)|0x18;if(stage+1==failures && style==1)value|=1;if(stage+1==failures && style==2)value|=0x8000000000000000ULL;if(value==expected)value^=0x10000;return value;}
