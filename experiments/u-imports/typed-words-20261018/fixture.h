#ifndef TYPED_WORD_FIXTURE_H
#define TYPED_WORD_FIXTURE_H
typedef unsigned int word_u32;
typedef unsigned long long word_u64;
struct Observation {word_u32 seed,result;word_u64 words[11];};
#ifdef EBPFOS_NATIVE_FIXTURE
static word_u64 native_cpu_mask;
static __attribute__((noinline)) unsigned read_mask_byte(word_u64 index) {
 return (unsigned)((native_cpu_mask>>((index&7)*8))&255);
}
#else
struct cpumask {unsigned long bits[1];};
extern struct cpumask __cpu_active_mask __attribute__((section(".ksyms")));
static __attribute__((noinline)) unsigned read_mask_byte(word_u64 index) {
 return ((volatile unsigned char *)&__cpu_active_mask)[index&7];
}
#endif
static __attribute__((always_inline)) inline void fill_record(struct Observation *p) {
 word_u32 seed=p->seed;
 #pragma unroll
 for(unsigned n=0;n<11;++n)p->words[n]=read_mask_byte(seed+n*17U);
 p->result=(word_u32)(p->words[0]+p->words[3]+p->words[7]+p->words[10]);
}
#endif
