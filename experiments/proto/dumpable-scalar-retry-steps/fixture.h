// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_WORDS 512
#define TRACE_EVENTS 1024
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ACTOR_FLAG 1024
#define EXPECT_FLAG 2048
#define DESIRED_FLAG 4096
#define OBSERVED_FLAG 8192
struct Store{U64 frame[128],input[INPUT_WORDS],control[5],trace[TRACE_EVENTS][3];};
static inline U64 staged_old(U64 expected,U64 stage,U64 style){U64 v;if(style==2)v=(expected&~3ULL)|((expected+1)&3);else if(style==1)v=(~expected&~3ULL)|((stage+1)&3);else v=0x13579bdf00000000ULL|((stage+1)*0x100)|((stage+1)&3);if(v==expected)v^=0x100000000ULL;return v;}
static inline void event(struct Store *s,U64 off,U64 flags,U64 value){U64 n=s->control[1]++;if(n<TRACE_EVENTS){s->trace[n][0]=off;s->trace[n][1]=flags;s->trace[n][2]=value;}else s->control[0]++;}
