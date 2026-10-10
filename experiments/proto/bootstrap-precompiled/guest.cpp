// SPDX-License-Identifier: GPL-2.0
using u64=unsigned long long;
static void out(char c){asm volatile("outb %0,$0xe9"::"a"(c));}
static void text(const char*s){while(*s)out(*s++);}
static void number(u64 n){char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static u64 clock(){unsigned a,d;asm volatile("lfence;rdtsc":"=a"(a),"=d"(d)::"memory");return (u64(d)<<32)|a;}
extern "C" __attribute__((section(".entry"))) void _start(){
 // First init action: call exact, previously admitted and JIT-compiled code.
 // The host loader has supplied paging, mapped text and stack. No allocator,
 // task, interrupts, per-CPU state, verifier or JIT is initialized here.
 auto component=reinterpret_cast<unsigned(*)(void*)>(0x50000);
 u64 begin=clock();unsigned result=component(nullptr);u64 elapsed=clock()-begin;
 text("PX3_BOOT result=");number(result);text(" call_tsc_ticks=");number(elapsed);text(" allocator=0 tasks=0 interrupts=0 verifier=0 jit=0\n");
 text("PX3_DONE\n");asm volatile("hlt");for(;;){}
}
