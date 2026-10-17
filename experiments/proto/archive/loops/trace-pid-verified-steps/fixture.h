// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <stdbool.h>
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 16384
#define TRACE_EVENTS 4096
#define LIST_OFFSET 64
#define UPPER_FIELD 40
#define UPPER0_OFFSET 4096
#define UPPER1_OFFSET 6144
#define LOWER0_OFFSET 8192
#define LOWER1_OFFSET 10240
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS]; unsigned char input[INPUT_BYTES]; U64 control[16],trace[TRACE_EVENTS][3];};
static inline void put32(unsigned char *p,unsigned off,U32 v){__builtin_memcpy(p+off,&v,4);}
static inline void put64(unsigned char *p,unsigned off,U64 v){__builtin_memcpy(p+off,&v,8);}
static inline unsigned upper_slot(U64 pid){return LIST_OFFSET+UPPER_FIELD+8*((pid>>22)&255);}
static inline unsigned lower_slot(U64 pid,unsigned upper){return upper+8*((pid>>14)&255);}
static inline unsigned bit_word(U64 pid,unsigned lower){return lower+8*((pid&16383)/64);}
// The test writer runs before source reads. This models legal finite sequence
// histories, not concurrent object lifetime or reader/writer synchronization.
static inline void apply_topology(unsigned char *p,U64 *c,bool last) {
 U64 pid=c[11],kind=c[0],base=c[7];
 bool upper=true,lower=true,bit=false;
 switch(kind) {
  case 0:break;
  case 1:bit=true;break;
  case 2:bit=true;upper=!last;break;
  case 3:bit=true;lower=!last;break;
  case 4:upper=last;bit=true;break;
  case 5:lower=last;bit=true;break;
  case 6:bit=!last;break;
  case 7:bit=last;break;
  default:upper=false;lower=false;break;
 }
 unsigned up=last?UPPER1_OFFSET:UPPER0_OFFSET,lo=last?LOWER1_OFFSET:LOWER0_OFFSET;
 put64(p,upper_slot(pid),upper?base+up:0);
 put64(p,lower_slot(pid,up),lower?base+lo:0);
 U64 value=0xa55aa55aa55aa55aULL,mask=1ULL<<(pid&63);value=bit?value|mask:value&~mask;
 put64(p,bit_word(pid,lo),value);
}
static inline void writer_before(unsigned char *p,U64 *c,U64 off,U64 width) {
 if(off==LIST_OFFSET && width==4) {
  if(c[5]){c[5]=0;U32 seq=(U32)(c[8]+2*(c[3]-1));if(c[3]<=c[2])seq+=2;put32(p,LIST_OFFSET,seq);}
  else {if(!c[4])c[3]++;c[4]++;U32 seq=(U32)(c[8]+2*(c[3]-1));put32(p,LIST_OFFSET,c[0]==9 || c[4]<=c[1]?seq|1:seq);}
 }
 if(off==upper_slot(c[11]) && width==8){c[4]=0;c[5]=1;apply_topology(p,c,c[3]>c[2]);}
}
