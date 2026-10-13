// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 2048
#define TRACE_EVENTS 8192
#define TK_OFFSET 64
#define TK_POINTER_OFFSET 8
#define CLOCK0_OFFSET 1024
#define CLOCK1_OFFSET 1536
#define CLOCK_FLAGS_OFFSET 96
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store { U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[16],trace[TRACE_EVENTS][3]; };
static inline void put32(unsigned char *p,unsigned off,U32 v){__builtin_memcpy(p+off,&v,4);}
static inline void put64(unsigned char *p,unsigned off,U64 v){__builtin_memcpy(p+off,&v,8);}
// control: kind, odd reads per attempt, failed attempts, attempt, poll,
// validation-next, switch count, address base, initial sequence, read errors, events.
static inline void writer_before(unsigned char *p,U64 *c,U64 off,U64 width) {
 if(off==TK_OFFSET && width==4) {
  if(c[5]) {c[5]=0;U32 seq=(U32)(c[8]+2*(c[3]-1));if(c[3]<=c[2])seq+=2;put32(p,TK_OFFSET,seq);}
  else {if(!c[4])c[3]++;c[4]++;U32 seq=(U32)(c[8]+2*(c[3]-1));put32(p,TK_OFFSET,c[0]==5 || c[4]<=c[1]?seq|1:seq);}
 }
 if(off==TK_OFFSET+TK_POINTER_OFFSET && width==8) {
  c[4]=0;c[5]=1;
  if(c[0]>=2 && c[0]<=4 && c[3]>c[2]){put64(p,off,c[7]+CLOCK1_OFFSET);c[6]++;}
 }
}
