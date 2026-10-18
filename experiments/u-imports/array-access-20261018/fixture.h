#ifndef ARRAY_FIXTURE_H
#define ARRAY_FIXTURE_H
typedef unsigned int array_u32;
typedef unsigned long long array_u64;
struct ArrayRow {array_u64 first,second,third,fourth,fifth;};
struct Observation {array_u32 seed,result;array_u64 words[11];};
static struct ArrayRow rows[8]={{1,2,3,4,5}};
static array_u64 cells[8]={1};
static __attribute__((noinline)) array_u64 guarded_read(array_u64 index) {
 if(index>=8)return 0x99;
 return rows[index].third;
}
static __attribute__((noinline)) array_u64 bounded_read(array_u64 index) {
 return cells[index&7];
}
static __attribute__((always_inline)) inline void fill_record(struct Observation *p) {
 array_u32 seed=p->seed;
 #pragma unroll
 for(unsigned n=0;n<8;++n) {
  rows[n].third=((array_u64)(seed+n*1009U)<<32)|(seed^(n*0x1020304U));
  cells[n]=rows[n].third+0xabcdefU;
 }
 for(unsigned n=0;n<11;++n)
  p->words[n]=guarded_read((seed+n)&15)^bounded_read(seed+n*17U);
 p->result=(array_u32)(p->words[0]^p->words[3]^p->words[7]^p->words[10]);
}
#endif
