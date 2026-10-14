// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define SAMPLE_EVENTS 256
#define TRACE_EVENTS 512
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define TSC_LIMIT 160000000ULL
// Input tags: 0 entry ticks, 1 starting counter, 2 current counter, 3 current ticks.
// Trace tag 4 marks a taken source back edge; it consumes no input.
struct Store {U64 frame[128],samples[SAMPLE_EVENTS][2],control[4],trace[TRACE_EVENTS][2];};
static inline void event(struct Store *s,U64 tag,U64 value){U64 n=s->control[1]++;if(n<TRACE_EVENTS){s->trace[n][0]=tag;s->trace[n][1]=value;}else s->control[0]++;}
static inline U64 input(struct Store *s,U64 tag){U64 n=s->control[2]++;U64 value=0;if(n<SAMPLE_EVENTS && n<s->control[3]){if(s->samples[n][0]!=tag)s->control[0]++;value=s->samples[n][1];}else s->control[0]++;event(s,tag,value);return value;}
