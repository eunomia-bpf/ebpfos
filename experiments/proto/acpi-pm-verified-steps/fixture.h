// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define SAMPLES 4096
#define TRACE_EVENTS 8192
#define MASK 0xffffffu
struct Store {U64 frame[128],port_word,samples[SAMPLES],control[8],trace[TRACE_EVENTS][4];};
static inline unsigned retry(unsigned a,unsigned b,unsigned c) {a&=MASK;b&=MASK;c&=MASK;return (a>b && a<c) || (b>c && b<a) || (c>a && c<b);}
static inline void append_event(struct Store *s,U64 kind,U64 site,U64 port,U64 value) {
 U64 n=s->control[2]++;if(n<TRACE_EVENTS){s->trace[n][0]=kind;s->trace[n][1]=site;s->trace[n][2]=port;s->trace[n][3]=value;}else s->control[3]++;
}
static inline U64 replay_global(struct Store *s,U64 site) {U64 value=(unsigned)s->port_word;append_event(s,0,site,4,value);return value;}
static inline U64 replay_port(struct Store *s,U64 port,U64 site) {
 U64 n=s->control[1]++,value=0;if(n<s->control[0] && n<SAMPLES)value=(unsigned)s->samples[n];else s->control[3]++;
 append_event(s,1,site,port,value);return value;
}
