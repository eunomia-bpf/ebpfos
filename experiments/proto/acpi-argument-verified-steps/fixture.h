// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define ADDRESS_BASE 0x100000000ULL
#define INPUT_BYTES 71168
#define SHORT_OFFSET 16
#define LONG_OFFSET 272
#define INFO_OFFSET 512
#define NODE_OFFSET 4096
#define NODE_BYTES 128
#define TRACE_EVENTS 2048
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define OPAQUE_STACK 0xcccc5555cccc5555ULL
struct Store{U64 frame[128];unsigned char input[INPUT_BYTES];U64 control[4],trace[TRACE_EVENTS][3];};
static inline void event(struct Store *s,U64 off,U64 flags,U64 value){U64 n=s->control[1]++;if(n<TRACE_EVENTS){s->trace[n][0]=off;s->trace[n][1]=flags;s->trace[n][2]=value;}else s->control[0]++;}
