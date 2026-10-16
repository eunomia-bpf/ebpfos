// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic instruction cost; these arrays are fixture data, not Linux globals.
#define SEC(name) __attribute__((section(name),used))
static unsigned long (*const bpf_ktime_get_ns)()=reinterpret_cast<unsigned long (*)()>(5);
struct Trial {unsigned index,kind; unsigned long count,result,duration;} state;
volatile unsigned long data4[4]={11,23,37,41};
volatile unsigned long data32[32]={11,23,37,41,53,67,73,89,97,107,127,131,139,151,163,173,
 181,197,211,223,233,241,251,263,277,283,307,311,331,347,353,367};
// A visible source bound makes the reference verifier-admissible. The late
// prototype uses the exact same body and additionally selects constant addresses.
extern "C" {
__attribute__((noinline)) unsigned long read4_before(unsigned i){if(i>=4)return -34UL;return data4[i];}
__attribute__((noinline)) unsigned long read4_after(unsigned i){if(i>=4)return -34UL;return data4[i];}
__attribute__((noinline)) unsigned long read32_before(unsigned i){if(i>=32)return -34UL;return data32[i];}
__attribute__((noinline)) unsigned long read32_after(unsigned i){if(i>=32)return -34UL;return data32[i];}
__attribute__((noinline)) unsigned long read32_unbounded(unsigned i){return data32[i];}
#define RUN(fn) unsigned n=state.count;if(n>128)n=128;unsigned i=state.index; \
 unsigned long sum=0,start=bpf_ktime_get_ns(); \
 _Pragma("clang loop unroll(disable)") for(unsigned k=0;k<n;k++)sum+=fn(i); \
 state.duration=bpf_ktime_get_ns()-start;state.result=sum;return 0;
SEC("syscall") int four_before(void *ctx){RUN(read4_before)}
SEC("syscall") int four_after(void *ctx){RUN(read4_after)}
SEC("syscall") int thirtytwo_before(void *ctx){RUN(read32_before)}
SEC("syscall") int thirtytwo_after(void *ctx){RUN(read32_after)}
SEC("syscall") int error_checked(void *ctx){RUN(read32_unbounded)}
char LICENSE[] SEC("license")="GPL";
}
