// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define INPUT_BYTES 2048
#define TRACE_EVENTS 4096
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define CURSOR_SENTINEL 0x55aa7799badcafe0ULL
#define EDGE_TAG 0xffffffffULL
struct Store {U64 frame[128];unsigned char input[INPUT_BYTES];U64 control[2],trace[TRACE_EVENTS][3];};
static inline int is_prefix(unsigned char v){return v==0x67 || v==0xf0 || (v&0xf0)==0x40;}
static inline void event(struct Store *s,U64 off,U64 kind,U64 value){U64 n=s->control[1]++;if(n<TRACE_EVENTS){s->trace[n][0]=off;s->trace[n][1]=kind;s->trace[n][2]=value;}else s->control[0]++;}
