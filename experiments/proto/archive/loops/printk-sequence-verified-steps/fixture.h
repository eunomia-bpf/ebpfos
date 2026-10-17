// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define INPUT_WORDS 62
#define TRACE_EVENTS 4096
#define ID_MASK ((1ULL<<62)-1)
#define FIRST_ID (ID_MASK-3)
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[16],trace[TRACE_EVENTS][3];};
// controls: sequence, head distance, failures, failure kind, final state,
// lost data, late head increment, attempts, state reads, faults, read count,
// initial-empty/reserved scenario, sequence stride on retry. Four descriptors
// and four 88-byte infos.
static inline void producer_event(struct Store *s,U64 offset,U64 width) {
 U64 *c=s->control;
 if(offset==40 && width==8) {
  c[7]++;c[8]=0;U64 seq=c[0]+(c[7]-1)*c[12],id=(FIRST_ID+seq)&ID_MASK,index=seq&3;s->input[5]=seq;
  s->input[3]=c[11]==1 ? ID_MASK-4 : id+c[1];
  U64 failing=c[7]<=c[2],state=failing && c[3]<2 ? c[3] : c[4];
  s->input[6+3*index]=(state<<62)|id;
  s->input[7+3*index]=c[5] ? 1 : 0x11223344;
  s->input[8+3*index]=c[5] ? 1 : 0x55667788;
  s->input[18+11*index]=failing && c[3]==2 ? seq+1 : seq;
 }
 U64 seq=s->input[5],id=(FIRST_ID+seq)&ID_MASK,index=seq&3;
 if(offset==48+24*index && width==8) {
  c[8]++;
  if(c[7]<=c[2] && ((c[3]==3 && c[8]==3) || (c[3]==4 && c[8]==2)))
   s->input[6+3*index]=(2ULL<<62)|((id+4)&ID_MASK);
  if(c[8]==3)s->input[3]+=c[6];
 }
}
static inline U64 expected_result(const struct Store *s) {
 if(s->control[11]==1)return 0;
 return s->control[0]+s->control[2]*s->control[12]+s->control[1]+1;
}
