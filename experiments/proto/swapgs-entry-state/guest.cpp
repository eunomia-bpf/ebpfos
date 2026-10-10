// SPDX-License-Identifier: GPL-2.0
using u64=unsigned long long;
static void out(char c){asm volatile("outb %0,$0xe9"::"a"(c));}
static void text(const char*s){while(*s)out(*s++);}
static void number(u64 n){char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static u64 clock(){unsigned a,d;asm volatile("lfence;rdtsc":"=a"(a),"=d"(d)::"memory");return (u64(d)<<32)|a;}
static u64 read_base(){u64 value;asm volatile("mov %%gs:0,%0":"=r"(value)::"memory");return value;}
static void swap(){asm volatile("swapgs":::"memory");}
extern "C" __attribute__((section(".entry"))) void _start(){
 *reinterpret_cast<volatile u64*>(0x60000)=0x60000;
 // GS_BASE starts at 0x30000; populate the other hardware GS base.
 asm volatile("wrmsr"::"c"(0xc0000102u),"a"(0x60000u),"d"(0u):"memory");
 unsigned bad=0;u64 before=read_base(),start=clock();
 for(unsigned i=0;i<64;++i){
  swap();u64 value=read_base();u64 expected=(i&1)?0x30000:0x60000;
  if(value!=expected)++bad;
  if(i<4){text("PX3_GS step=");number(i+1);text(" cpl=0 value=");number(value);text(" expected=");number(expected);text("\n");}
 }
 u64 elapsed=clock()-start,after=read_base();
 if(before!=0x30000||after!=before)++bad;
 text("PX3_GS_DONE swaps=64 mismatches=");number(bad);text(" before=");number(before);text(" after=");number(after);text(" elapsed_tsc_ticks=");number(elapsed);text("\n");
 // Warm timing: paired operation preserves the starting GS state.
 for(unsigned round=0;round<9;++round){
  start=clock();for(unsigned i=0;i<20000;++i){swap();swap();}elapsed=clock()-start;
  text("PX3_GS_COST round=");number(round);text(" pairs=20000 tsc_ticks=");number(elapsed);text("\n");
 }
 text("PX3_DONE\n");asm volatile("hlt");for(;;){}
}
