// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define NODE_WORDS 72
#define MAX_DEPTH 11
#define PAYLOAD_WORD (2+2*MAX_DEPTH*NODE_WORDS)
#define INPUT_WORDS (PAYLOAD_WORD+2)
#define TRACE_EVENTS 4096
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[12],trace[TRACE_EVENTS][3];};
static inline unsigned node_word(unsigned group,unsigned level){return 2+(group*MAX_DEPTH+level)*NODE_WORDS;}
static inline U64 normalize(struct Store *s,U64 value) {
 U64 base=s->frame[0];return value>=base && value<base+sizeof(s->input) ? value-base+4096 : value;
}
// Controls: faults, events, depth, remaining retries, final kind, active group,
// staged publications, index. The private arrays stay allocated throughout.
static inline void producer_event(struct Store *s,U64 offset,U64 width) {
 unsigned depth=s->control[2];if(!depth || depth>MAX_DEPTH || width!=8 || !s->control[3])return;
 unsigned group=s->control[5]&1,leaf=node_word(group,depth-1),slot=s->control[7]&63;
 if(offset!=(leaf+5+slot)*8)return;
 unsigned next=group^1,newleaf=node_word(next,depth-1);U64 base=s->frame[0];
 s->input[newleaf+5+slot]=s->control[4]==3 ? 0 : base+PAYLOAD_WORD*8;
 s->input[1]=(base+node_word(next,0)*8)|2;
 if(!--s->control[3]) {
  if(s->control[4]==1)s->input[1]=base+PAYLOAD_WORD*8;
  else if(s->control[4]==2)s->input[1]=0;
 }
 s->input[leaf+5+slot]=1026;s->control[5]=next;s->control[6]++;
}
static inline void trace_event(struct Store *s,U64 address,U64 kind,U64 value) {
 U64 count=s->control[1]++;
 if(count<TRACE_EVENTS){s->trace[count][0]=address;s->trace[count][1]=kind;s->trace[count][2]=value;}
}
static inline int pointer_word(unsigned word) {
 if(word==1)return 1;
 if(word<2 || word>=PAYLOAD_WORD)return 0;
 unsigned field=(word-2)%NODE_WORDS;return field==1 || field==2 || (field>=5 && field<69);
}
