/* SPDX-License-Identifier: GPL-2.0-only */
/* One instruction-family control. The native guest calls the unchanged
 * Linux CPU proof service; the other guest executes MC-lifted source asm.
 * BPF is only the transport to the native oracle in its separate guest. */
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#ifdef NATIVE_KERNEL_ORACLE
extern unsigned long bpf_ebpfos_x86_read_cr3(void) __attribute__((section(".ksyms")));
extern unsigned long bpf_ebpfos_x86_reload_cr3(void) __attribute__((section(".ksyms")));
static unsigned long read_cr3(void) { return bpf_ebpfos_x86_read_cr3(); }
#else
static unsigned long read_cr3(void) {
 unsigned long value;asm volatile("mov %%cr3,%0":"=r"(value));return value;
}
#endif
SEC("syscall") int write_closure_driver(const struct request *request) {
 unsigned seed=request->seed&511;
 unsigned long a=(seed*0x9e3779b97f4a7c15UL)^0x123456789abcdef0UL;
 unsigned long b=(a<<17)|(a>>47),before=read_cr3();
 int status=0;
#ifdef NATIVE_KERNEL_ORACLE
 status=bpf_ebpfos_x86_reload_cr3();
#else
 if(request->function&1)
  asm volatile("mov %%cr3,%%r10;mov %%r10,%%cr3":: :"r10","memory");
 else
  asm volatile("mov %%cr3,%%rax;mov %%rax,%%cr3":: :"rax","memory");
#endif
 unsigned long after=read_cr3();
 closure_answer.result=status;
 closure_answer.untouched=before!=after;
 closure_answer.values[0]=a;closure_answer.values[1]=b;
 closure_answer.values[2]=(a+b)^(seed+request->function);
 closure_answer.values[3]=before==after;
 return 0;
}
char closure_license[] SEC("license")="GPL";
