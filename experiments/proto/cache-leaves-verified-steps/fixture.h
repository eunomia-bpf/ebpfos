// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define SAMPLE_EVENTS 256
#define TRACE_EVENTS 512
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define EDGE_TAG 0xffffffffULL
struct Store {U64 frame[128],samples[SAMPLE_EVENTS],control[5],trace[TRACE_EVENTS][3];};
static inline void event(struct Store *s,U64 leaf,U64 index,U64 value){U64 n=s->control[1]++;if(n<TRACE_EVENTS){s->trace[n][0]=leaf;s->trace[n][1]=index;s->trace[n][2]=value;}else s->control[0]++;}
static inline U64 query(struct Store *s,U64 leaf,U64 index){U64 n=s->control[2]++,value=0;if(leaf!=s->control[4] || index!=n)s->control[0]++;if(n<s->control[3] && n<SAMPLE_EVENTS)value=s->samples[n];else s->control[0]++;event(s,leaf,index,value);return value;}
