#ifndef GLOBAL_SPANS_FIXTURE_H
#define GLOBAL_SPANS_FIXTURE_H
typedef unsigned int word_u32;
typedef unsigned long long word_u64;
struct Observation {word_u32 seed,result;word_u64 words[11];};
#ifdef EBPFOS_NATIVE_FIXTURE
static word_u32 native_apic_ids[8];
static __attribute__((noinline)) word_u32 read_apic_id(word_u64 index) {
 return native_apic_ids[index&3];
}
#else
// Exact scalar-storage wrapper from the matching runtime358 BTF VAR.
struct __btf_global_storage_4518 {word_u32 __value[8];};
extern struct __btf_global_storage_4518 cpuid_to_apicid __attribute__((section(".ksyms")));
static __attribute__((noinline)) word_u32 read_apic_id(word_u64 index) {
 return cpuid_to_apicid.__value[index&3];
}
#endif
static __attribute__((always_inline)) inline void fill_record(struct Observation *p) {
 #pragma unroll
 for(unsigned n=0;n<11;++n)p->words[n]=read_apic_id(p->seed+n*17U);
 p->result=(word_u32)(p->words[0]+p->words[3]+p->words[7]+p->words[10]);
}
#endif
