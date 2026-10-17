// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <stdbool.h>
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 128
#define INPUT_BYTES 81920
#define INPUT_WORDS (INPUT_BYTES/4)
#define TRACE_EVENTS 4096
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
#define ADDRESS_BASE 0x100000000ULL
#define OBJECT_OFFSET 1024
#define MAX_NODES 63
#define OBJECT_BYTES 608
#define NODE_OFFSET 544
struct Store {U64 frame[FRAME_WORDS];U32 input[INPUT_WORDS];U64 control[16],trace[TRACE_EVENTS][3];};
static inline void put32(unsigned char *p,unsigned off,U32 v){__builtin_memcpy(p+off,&v,4);}
static inline void put64(unsigned char *p,unsigned off,U64 v){__builtin_memcpy(p+off,&v,8);}
static inline U64 get64(const unsigned char *p,unsigned off){U64 v;__builtin_memcpy(&v,p+off,8);return v;}
static inline unsigned object_offset(unsigned generation,unsigned i){return OBJECT_OFFSET+(generation*MAX_NODES+i)*OBJECT_BYTES;}
// A deterministic test writer changes only the sequence and root fields before
// a validation read. Both generations' objects stay alive and immutable.
static inline void writer_before(unsigned char *p,U64 *c,U64 off,U64 width){
 if(off!=0 || width!=4)return;
 if(!c[3]){c[2]++;c[3]=1;put32(p,0,(U32)(c[1]+2*(c[2]-1)));}
 else{c[3]=0;if(c[2]<=c[0]){
  put32(p,0,(U32)(c[1]+2*c[2]));
  if(c[2]==c[0]){put64(p,8,c[12]);put64(p,16,c[13]);}
 }}
}
