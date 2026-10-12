// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned long long U64;
#define TRACE_EVENTS 8192
struct __attribute__((aligned(64))) Store {U64 frame[128],area[8],globals[4],control[16],trace[TRACE_EVENTS][3];};
static inline unsigned word(const struct Store *s,unsigned offset) {unsigned shift=(offset&7)*8;return (unsigned)(s->area[offset/8]>>shift);}
static inline void put_word(struct Store *s,unsigned offset,unsigned value) {unsigned shift=(offset&7)*8;U64 mask=0xffffffffULL<<shift;s->area[offset/8]=(s->area[offset/8]&~mask)|((U64)value<<shift);}
static inline void set_data(struct Store *s,U64 generation) {
 for(unsigned bank=0;bank<2;bank++) {
  put_word(s,bank*16,(unsigned)s->control[2]+(unsigned)(generation*(bank+1))+(bank?0x80000000u:0));
  put_word(s,bank*16+4,((unsigned)s->control[3]+bank)&127);
  s->area[bank*2+1]=s->control[4]+generation*0x1234567ULL+bank*0x1122334455667788ULL;
 }
}
static inline void writer_before(struct Store *s,U64 offset,U64 width) {
 if(offset==32 && width==4 && (s->control[5]&1) && s->control[6]<s->control[0]) {
  s->control[10]++;put_word(s,32,word(s,32)+(unsigned)s->control[1]);set_data(s,s->control[10]);
 }
}
static inline void event(struct Store *s,U64 tag,U64 flags,U64 value) {
 U64 n=s->control[8]++;if(n<TRACE_EVENTS){s->trace[n][0]=tag;s->trace[n][1]=flags;s->trace[n][2]=value;}else s->control[9]++;
 if(tag==32 && flags==260){s->control[5]++;if(!(s->control[5]&1))s->control[6]++;}
 if(tag==128){s->globals[2]=value;s->control[7]++;}
}
static inline U64 read_area(struct Store *s,U64 offset,U64 width) {
 writer_before(s,offset,width);U64 value=0;
 unsigned slot=(unsigned)(offset>>3)&7;
 if(width==4 && offset<64 && !(offset&3))value=(unsigned)(s->area[slot]>>((offset&7)*8));
 else if(width==8 && offset<64 && !(offset&7))value=s->area[slot];else s->control[9]++;
 event(s,offset,width|256,value);return value;
}
