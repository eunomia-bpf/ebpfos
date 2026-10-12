// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
typedef unsigned U32;
#define FRAME_WORDS 512
#define INPUT_WORDS 8224
#define TRACE_EVENTS 8192
#define ROOT_OFFSET 64
#define SEQ_OFFSET 72
#define INODE_OFFSET 128
#define NODE_OFFSET 256
#define NODE_STRIDE 256
#define NODE_INODE 128
#define NODE_KEY 168
#define ADDRESS_BASE 0x100000000ULL
#define RESULT_SENTINEL 0xa55a1234deadcafeULL
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[16],trace[TRACE_EVENTS][3];};
static inline void put_sequence(struct Store *s,U32 sequence){((U32 *)s->input)[SEQ_OFFSET/4]=sequence;}
static inline void writer_before(struct Store *s,U64 offset,U64 width) {
 U64 *c=s->control;if(offset!=SEQ_OFFSET || width!=4)return;
 if(c[7]==0){c[6]++;c[7]=1;c[8]=0;if(c[5]==1 && c[6]>c[4]){s->input[ROOT_OFFSET/8]=c[1];c[11]++;}}
 U32 even=(U32)(c[2]+2*(c[6]-1));
 if(c[7]==1){c[8]++;put_sequence(s,c[8]<=c[3]?even|1:even);if(c[8]>c[3])c[7]=2;}
 else if(c[7]==2){c[9]++;put_sequence(s,even+(c[6]<=c[4]?2:0));c[7]=c[6]<=c[4]?0:3;}
}
static inline void writer_after(struct Store *s,U64 offset,U64 width) {
 if(offset!=ROOT_OFFSET || width!=8)return;s->control[10]++;
 if(s->control[5]==2 && !s->control[11]) {
  s->input[ROOT_OFFSET/8]=s->control[1];put_sequence(s,(U32)(s->control[2]+2*s->control[6]));s->control[11]++;
 }
}
