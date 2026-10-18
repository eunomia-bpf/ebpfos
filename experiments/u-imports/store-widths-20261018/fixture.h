#ifndef FIELD_FIXTURE_H
#define FIELD_FIXTURE_H
typedef unsigned int field_u32;
typedef unsigned short field_u16;
typedef unsigned long long field_u64;
struct State {field_u32 first,second;field_u16 third,fourth;field_u32 marker;field_u64 wide;};
struct Observation {field_u32 seed,result;struct State state;field_u64 words[8];};
static __attribute__((always_inline)) inline void fill_record(struct Observation *p) {
 field_u32 seed=p->seed;
 p->state.first=seed*17U+3U;p->state.second=(seed^0xa5a5b6b6U)+0x81234567U;
 p->state.third=(field_u16)(seed>>3);p->state.fourth=(field_u16)(seed*31U+0x1234U);
 p->state.marker=0x7e9abc01U^seed;p->state.wide=((field_u64)seed<<32)|(seed+0x98765432U);
 #pragma unroll
 for(unsigned n=0;n<8;++n)p->words[n]=((field_u64)(seed+n*0x01010101U)<<32)|(seed^(n*0x1020304U));
 p->result=p->state.first+p->state.second+p->state.third+p->state.fourth+p->state.marker+(field_u32)p->state.wide;
}
#endif
