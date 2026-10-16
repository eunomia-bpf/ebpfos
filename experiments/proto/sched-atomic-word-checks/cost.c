// SPDX-License-Identifier: GPL-2.0-only
#define SEC(name) __attribute__((section(name),used))
static unsigned long (*const now)(void)=(void *)5;
struct cpumask {unsigned long bits[1];};
extern struct cpumask sd_sysctl_cpus SEC(".ksyms");
__attribute__((noinline)) unsigned long word_before(unsigned bit __attribute__((btf_decl_tag("arg:max:63")))) {
 return __sync_fetch_and_or(((unsigned long *)&sd_sysctl_cpus)+(bit>>6),1UL<<(bit&63));
}
__attribute__((noinline)) unsigned long word_after(unsigned bit) {
 return __sync_fetch_and_or(((unsigned long *)&sd_sysctl_cpus)+(bit>>6),1UL<<(bit&63));
}
#define RUN(fn,bit) unsigned long initial=sd_sysctl_cpus.bits[0],start=now();unsigned long sum=0; \
 _Pragma("clang loop unroll(disable)") for(unsigned i=0;i<128;i++)sum+=fn(bit); \
 unsigned long duration=now()-start; \
 if(sum!=initial+127*(initial|(1UL<<(bit)))||sd_sysctl_cpus.bits[0]!=(initial|(1UL<<(bit))))return 0x80000000U; \
 return duration;
SEC("syscall") int before_zero(void *ctx){RUN(word_before,0)}
SEC("syscall") int after_zero(void *ctx){RUN(word_after,0)}
SEC("syscall") int before_middle(void *ctx){RUN(word_before,31)}
SEC("syscall") int after_middle(void *ctx){RUN(word_after,31)}
SEC("syscall") int before_high(void *ctx){RUN(word_before,63)}
SEC("syscall") int after_high(void *ctx){RUN(word_after,63)}
SEC("syscall") int error_low(void *ctx){unsigned long initial=sd_sysctl_cpus.bits[0];int r=word_after(64);return initial==sd_sysctl_cpus.bits[0]?r:0;}
SEC("syscall") int error_high(void *ctx){unsigned long initial=sd_sysctl_cpus.bits[0];int r=word_after(0xffffffffU);return initial==sd_sysctl_cpus.bits[0]?r:0;}
SEC("syscall") int invalid_entry(void *ctx){word_before(64);return 0;}
char LICENSE[] SEC("license")="GPL";
