#ifndef SCALAR_OBSERVATIONS_FIXTURE_H
#define SCALAR_OBSERVATIONS_FIXTURE_H
typedef unsigned int word_u32;
typedef unsigned long long word_u64;
struct Observation {word_u32 seed,result;word_u64 words[11];};
struct leaf {word_u64 value;};
struct local_packet {struct leaf *node;};
__attribute__((noinline)) word_u64 observe(struct local_packet *packet) {
 if(!packet || !packet->node)return 0;
 word_u64 value=packet->node->value;
 __asm__ volatile(""::"r"(packet->node):"memory");
 return value;
}
static __attribute__((always_inline)) inline void fill_record(struct Observation *p) {
 struct leaf item;struct local_packet packet={&item};
 #pragma unroll
 for(unsigned n=0;n<11;++n){item.value=(word_u64)(p->seed+n*17U)*0x100000003ULL;p->words[n]=observe(&packet);}
 p->result=(word_u32)(p->words[0]^p->words[3]^p->words[7]^p->words[10]);
}
#endif
