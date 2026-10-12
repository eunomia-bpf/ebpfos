// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define FRAME_WORDS 128
#define MAX_DEPTH 11
#define NODE_WORDS 72
#define PAYLOAD_WORD (2+MAX_DEPTH*NODE_WORDS)
#define INPUT_WORDS (PAYLOAD_WORD+2)
#define TRACE_EVENTS 256
struct Store {U64 frame[FRAME_WORDS],input[INPUT_WORDS],control[8],trace[TRACE_EVENTS][3];};
static inline unsigned node_word(unsigned level){return 2+level*NODE_WORDS;}
static inline U64 normalize(struct Store *s,U64 value) {
 U64 base=s->frame[0];return value>=base && value<base+sizeof(s->input) ? value-base+4096 : value;
}
static inline int pointer_word(unsigned word) {
 if(word==1)return 1;if(word<2 || word>=PAYLOAD_WORD)return 0;
 unsigned field=(word-2)%NODE_WORDS;return field==1 || field==2 || (field>=5 && field<69);
}
static inline void trace_event(struct Store *s,U64 address,U64 kind,U64 value) {
 U64 count=s->control[1]++;if(count<TRACE_EVENTS){s->trace[count][0]=address;s->trace[count][1]=kind;s->trace[count][2]=(kind&1)?normalize(s,value):value;}
}
