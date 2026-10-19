// SPDX-License-Identifier: GPL-2.0-only
#pragma once
typedef unsigned int word_u32;
typedef unsigned long long word_u64;
struct Observation { word_u32 seed, result; word_u64 words[11]; };
#ifndef EBPFOS_COMPILED_FIXTURE
struct cpumask { unsigned long bits[1]; };
#ifdef EBPFOS_NATIVE_FIXTURE
static struct cpumask native_mask;
static __attribute__((noinline)) unsigned query(const struct cpumask *p, unsigned code) {
  return code + (p ? __builtin_popcountl(p->bits[0]) : 0);
}
#else
extern struct cpumask __cpu_active_mask __attribute__((section(".ksyms")));
extern unsigned bpf_cpumask_weight(const struct cpumask *) __attribute__((section(".ksyms")));
__attribute__((noinline)) unsigned query(const struct cpumask *p, unsigned code) {
  return code + (p ? bpf_cpumask_weight(p) : 0);
}
#endif
static __attribute__((always_inline)) inline void fill_record(struct Observation *p) {
  word_u32 seed=p->seed;
  #pragma unroll
  for (unsigned n=0; n<11; ++n) {
    unsigned code=seed+n*0x9e3779b9U;
#ifdef EBPFOS_NATIVE_FIXTURE
    const struct cpumask *mask=&native_mask;
#else
    const struct cpumask *mask=&__cpu_active_mask;
#endif
    p->words[n]=query(code&1 ? mask : (const struct cpumask *)0, code);
  }
  p->result=(word_u32)(p->words[0]+p->words[3]+p->words[7]+p->words[10]);
}
#endif
