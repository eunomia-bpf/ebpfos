// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name),used))
static unsigned long (*const now)(void)=(void *)5;
struct cpumask{unsigned long bits[1];};
extern struct cpumask __cpu_online_mask SEC(".ksyms");
struct State{unsigned index,pad;unsigned long count,result,duration;} state;
__attribute__((noinline)) unsigned long word_before(unsigned index __attribute__((btf_decl_tag("arg:max:0")))){
 return ((volatile unsigned long *)&__cpu_online_mask)[index];
}
__attribute__((noinline)) unsigned long word_after(unsigned index){
 return ((volatile unsigned long *)&__cpu_online_mask)[index];
}
#define RUN(fn,idx) unsigned n=state.count;if(n>128)n=128;unsigned long sum=0,start=now(); \
 _Pragma("clang loop unroll(disable)") for(unsigned i=0;i<n;i++)sum+=fn(idx); \
 state.result=sum;state.duration=now()-start;return 0;
SEC("syscall") int before_entry(void *ctx){unsigned index=state.index;if(index)return -34;RUN(word_before,index)}
SEC("syscall") int after_entry(void *ctx){unsigned index=state.index;RUN(word_after,index)}
SEC("syscall") int invalid_entry(void *ctx){return word_before(1);}
char LICENSE[] SEC("license")="GPL";
