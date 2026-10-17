// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define INPUT_WORDS 256
#define TRACE_EVENTS 8192
#define SEQ_OFFSET 64
#define SEC_OFFSET 128
#define REAL_OFFSET 160
#define NSEC_OFFSET 184
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[16],trace[TRACE_EVENTS][3];};
// Controls: initial seconds/nsec/offset/sequence; odd reads; failed validations;
// floor advance; attempt/phase/polls/validation/floor-read/fault/event counters.
static inline void writer_before(struct Store *s,U64 offset,U64 width) {
 U64 *c=s->control;if(offset!=SEQ_OFFSET || width!=4)return;
 if(c[8]==0) {
  c[7]++;c[8]=1;c[9]=0;
  s->input[SEC_OFFSET/8]=c[0]+c[7]-1;
  s->input[NSEC_OFFSET/8]=(c[1]+111*(c[7]-1))%1000000000;
  s->input[REAL_OFFSET/8]=c[2]+250000000*(c[7]-1);
 }
 U64 even=(unsigned)(c[3]+2*(c[7]-1));
 if(c[8]==1) {c[9]++;s->input[SEQ_OFFSET/8]=c[9]<=c[4]?even|1:even;if(c[9]>c[4])c[8]=2;}
 else if(c[8]==2) {c[10]++;s->input[SEQ_OFFSET/8]=(unsigned)(even+(c[7]<=c[5]?2:0));c[8]=c[7]<=c[5]?0:3;}
}
static inline void writer_after(struct Store *s,U64 offset,U64 width) {
 if(offset==0 && width==8){s->control[11]++;s->input[0]+=s->control[6];}
}
