// SPDX-License-Identifier: GPL-2.0
// Freestanding privileged guest. The emitter lives in the host, not the product.
using u64 = unsigned long long;
using u32 = unsigned;
extern "C" void _start();
static void out(char c) { asm volatile("outb %0,$0xe9" :: "a"(c)); }
static void text(const char *s) { while (*s) out(*s++); }
static void number(u64 n) { char b[24]; unsigned k=0; do { b[k++]=char('0'+n%10); n/=10; } while(n); while(k)out(b[--k]); }
static u64 clock() { unsigned a,d; asm volatile("lfence;rdtsc" : "=a"(a),"=d"(d)::"memory"); return (u64(d)<<32)|a; }
static u64 flags() { u64 f; asm volatile("pushfq;pop %0":"=r"(f)::"memory"); return f; }
static void restore(u64 f) { asm volatile("push %0;popfq"::"r"(f):"memory","cc"); }
static u64 native_irq(u64) { u64 f; asm volatile("pushfq;pop %0;cli;push %0;popfq":"=r"(f)::"memory","cc");return f; }
static u64 native_msr(u64 index) { unsigned a,d; asm volatile("rdmsr":"=a"(a),"=d"(d):"c"(unsigned(index)));return (u64(d)<<32)|a; }
static u64 native_cpu(u64) { u64 v;asm volatile("mov %%gs:0,%0":"=r"(v));return v; }
static volatile u64 sink;
using fn=u64(*)(u64);
extern "C" __attribute__((section(".entry"))) void _start() {
  // IF starts disabled. No interrupt controller is configured in this probe.
  restore(flags()|0x200);
  auto save=reinterpret_cast<fn>(0x40000); auto undo=reinterpret_cast<fn>(0x40100);
  u64 before=flags(), saved=save(0), disabled=flags();undo(saved);u64 after=flags();
  text("PX3_IRQ before=");number((before>>9)&1);text(" saved=");number((saved>>9)&1);text(" during=");number((disabled>>9)&1);text(" after=");number((after>>9)&1);text("\n");
  const char *names[]={"irq_pair","rdmsr_gsbase","this_cpu"};
  fn emitted[]={reinterpret_cast<fn>(0x40200),reinterpret_cast<fn>(0x40300),reinterpret_cast<fn>(0x40400)};
  fn native[]={native_irq,native_msr,native_cpu};
  for(unsigned op=0;op<3;++op) {
    u64 input=op==1?0xc0000101:0;
    u64 a=native[op](input),b=emitted[op](input);
    text("PX3_VALUE op=");text(names[op]);text(" native=");number(a);text(" emitted=");number(b);text("\n");
    for(unsigned round=0;round<9;++round)for(unsigned mode=0;mode<3;++mode) {
      u64 total=0,start=clock();
      for(unsigned i=0;i<20000;++i) {
        if(mode==0) { if(op==0)total+=native_irq(input);else if(op==1)total+=native_msr(input);else total+=native_cpu(input); }
        else if(mode==1)total+=native[op](input);
        else total+=emitted[op](input);
      }
      u64 elapsed=clock()-start;sink=total;
      text("PX3_CYCLES op=");text(names[op]);text(" round=");number(round);text(" mode=");number(mode);text(" calls=20000 ticks=");number(elapsed);text("\n");
    }
  }
  text("PX3_DONE\n");asm volatile("hlt");for(;;){}
}
