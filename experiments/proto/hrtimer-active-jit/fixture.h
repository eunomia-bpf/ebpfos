// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 1024
#define TRACE_EVENTS 4096
#define TIMER_OFFSET 64
#define TIMER_BASE_OFFSET 48
#define TIMER_STATE_OFFSET 56
#define BASE0_OFFSET 256
#define BASE1_OFFSET 384
#define BASE_SEQ_OFFSET 16
#define BASE_RUNNING_OFFSET 32
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[16],trace[TRACE_EVENTS][3]; };
static inline void put32(struct Store *s,unsigned offset,U32 value) {__builtin_memcpy(s->input+offset,&value,4);}
static inline void put64(struct Store *s,unsigned offset,U64 value) {__builtin_memcpy(s->input+offset,&value,8);}
static inline void writer_before(struct Store *s,U64 offset,U64 width) {
 U64 *c=s->control;
 if(offset==TIMER_OFFSET+TIMER_BASE_OFFSET && width==8) {
  c[3]++;
  if(c[0]==8 && c[3]==2 && !c[4]){put64(s,offset,c[5]+BASE1_OFFSET);c[4]=1;}
 }
 if(offset==BASE0_OFFSET+BASE_SEQ_OFFSET && width==4) {
  c[2]++;
  if(c[0]==6 && !c[4]){put64(s,TIMER_OFFSET+TIMER_BASE_OFFSET,c[5]+BASE1_OFFSET);c[4]=1;}
  if(c[0]>=3 && c[0]<=6 && c[2]==c[1]+1)put32(s,offset,2);
  if(c[0]==7 && c[2]==2 && !c[4]){put32(s,offset,2);put64(s,BASE0_OFFSET+BASE_RUNNING_OFFSET,c[5]+TIMER_OFFSET);c[4]=1;}
 }
 if(offset==TIMER_OFFSET+TIMER_STATE_OFFSET && width==1 && c[0]==9 && !c[4]) {
  put32(s,BASE0_OFFSET+BASE_SEQ_OFFSET,2);s->input[offset]=1;c[4]=1;
 }
}
