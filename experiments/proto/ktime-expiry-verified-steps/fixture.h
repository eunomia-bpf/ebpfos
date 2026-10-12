// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_WORDS 256
#define TRACE_EVENTS 8192
#define SEQ_OFFSET 64
#define ID_OFFSET 256
#define CYCLE_OFFSET 88
#define BASE_OFFSET 112
#define XTIME_OFFSET 104
#define READ_SHIFT_OFFSET 100
#define MULT_OFFSET 260
#define SHIFT_OFFSET 264
#define MAX_OFFSET 272
#define SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[16],trace[TRACE_EVENTS][3];};
static inline void put32(struct Store *s,unsigned offset,U32 value){((U32 *)s->input)[offset/4]=value;}
static inline void writer_before(struct Store *s,U64 offset,U64 width) {
 U64 *c=s->control;if(offset!=SEQ_OFFSET || width!=4)return;
 if(c[8]==0) {
  c[7]++;c[8]=1;c[9]=0;
  s->input[CYCLE_OFFSET/8]=c[0]+100*(c[7]-1);
  s->input[BASE_OFFSET/8]=c[1]+17*(c[7]-1);
  s->input[XTIME_OFFSET/8]=c[2]+3*(c[7]-1);
  if(c[6]==2 && c[7]>c[5])put32(s,ID_OFFSET,8);
 }
 U32 even=(U32)(c[3]+2*(c[7]-1));
 if(c[8]==1){c[9]++;put32(s,SEQ_OFFSET,c[9]<=c[4]?even|1:even);if(c[9]>c[4])c[8]=2;}
 else if(c[8]==2){c[10]++;put32(s,SEQ_OFFSET,even+(c[7]<=c[5]?2:0));c[8]=c[7]<=c[5]?0:3;}
}
