// SPDX-License-Identifier: GPL-2.0
// Native freestanding handover control, not an eBPF implementation.
using u64 = unsigned long long;
struct Frame { u64 r15, r14, r13, r12, bx, bp; void (*resume)(); };
struct Task { Frame *sp; u64 id, register_errors, last_errors, resumed; };
struct Transfer { Frame *sp; Task *prev; };
static_assert(sizeof(Frame)==56 && sizeof(Transfer)==16);
static Task tasks[2];
static u64 errors, pointer_errors, stack_errors, worker_calls;
static bool checking;
using Switch = Task *(*)(Task *,Task *);
static Switch selected;
static unsigned mode;
extern "C" Task *native_switch(Task *,Task *);
extern "C" Task *compiled_switch(Task *,Task *);
extern "C" Task *checked_switch(Task *,Task *,Switch);
extern "C" __attribute__((noinline)) Transfer prepare_transfer(Task *prev,Task *next,Frame *live) {
 prev->sp=live;
 return {next->sp,prev};
}
static void out(char c) { asm volatile("outb %0,$0xe9"::"a"(c)); }
static void text(const char *s) { while(*s)out(*s++); }
static void number(u64 n) {char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static void field(const char *s,u64 n){text(" ");text(s);text("=");number(n);}
static u64 clock(){unsigned a,d;asm volatile("lfence;rdtsc;lfence":"=a"(a),"=d"(d)::"memory");return (u64(d)<<32)|a;}
static u64 rsp(){u64 v;asm volatile("mov %%rsp,%0":"=r"(v));return v;}
static u64 flags(){u64 v;asm volatile("pushfq;popq %0":"=r"(v));return v;}
static u64 *worker_base(){return reinterpret_cast<u64 *>(0x180000);}
static void initialize() {
 tasks[0]={nullptr,0,0,0,0};tasks[1]={nullptr,1,0,0,0};
 auto *stack=worker_base();for(unsigned i=0;i<4096;i++)stack[i]=0xdadadadadadadadaULL;
 auto *f=reinterpret_cast<Frame *>(0x188000-64);
 *f={0x1515151500000001ULL,0x1414141400000001ULL,0x1313131300000001ULL,
     0x1212121200000001ULL,0xbbbbbbbb00000001ULL,0xbfbfbfbf00000001ULL,nullptr};
 extern void worker();f->resume=worker;tasks[1].sp=f;
}
static void locals_check(volatile u64 *words,u64 *const volatile *address,u64 expected,bool worker) {
 for(unsigned i=0;i<8;i++)errors+=words[i]!=(expected+i);
 pointer_errors+=*address!=const_cast<u64 *>(&words[3]);
 stack_errors+=worker?(rsp()<0x180000 || rsp()>=0x188000):(rsp()<0x1e0000 || rsp()>=0x1f0000);
 stack_errors+=bool(flags()&512);
}
__attribute__((noinline)) void worker() {
 volatile u64 words[8];u64 *volatile address=const_cast<u64 *>(&words[3]);
 for(unsigned i=0;i<8;i++)words[i]=0x2020202000000000ULL+i;
 for(;;){
  if(checking){locals_check(words,&address,0x2020202000000000ULL,true);++worker_calls;
   checked_switch(&tasks[1],&tasks[0],selected);
   locals_check(words,&address,0x2020202000000000ULL,true);
  } else selected(&tasks[1],&tasks[0]);
 }
}
static void checked_run() {
 errors=pointer_errors=stack_errors=worker_calls=0;checking=true;initialize();
 volatile u64 words[8];u64 *volatile address=const_cast<u64 *>(&words[3]);
 for(unsigned i=0;i<8;i++)words[i]=0x3030303000000000ULL+i;
 u64 first=0;
 for(unsigned i=0;i<512;i++) {
  locals_check(words,&address,0x3030303000000000ULL,false);
  checked_switch(&tasks[0],&tasks[1],selected);
  locals_check(words,&address,0x3030303000000000ULL,false);
  if(!i)first=reinterpret_cast<u64>(tasks[1].sp);
 }
 u64 regs=tasks[0].register_errors+tasks[1].register_errors;
 u64 last=tasks[0].last_errors+tasks[1].last_errors;
 bool inactive= reinterpret_cast<u64>(tasks[1].sp)>=0x180000 && reinterpret_cast<u64>(tasks[1].sp)+sizeof(Frame)<=0x188000;
 bool active= reinterpret_cast<u64>(tasks[0].sp)>=0x1e0000 && reinterpret_cast<u64>(tasks[0].sp)+sizeof(Frame)<=0x1f0000;
 errors+=!inactive || !active || worker_calls!=512 || tasks[0].resumed!=512 || tasks[1].resumed!=511;
 // The final worker call is suspended, so its return checks execute 511 times.
 for(unsigned i=0;i<8;i++)stack_errors+=worker_base()[i]!=0xdadadadadadadadaULL;
 text("PX3_SWITCH_CHECK");field("mode",mode);field("roundtrips",512);field("handovers",1024);
 field("driver_resumed",tasks[0].resumed);field("worker_resumed",tasks[1].resumed);
 field("worker_calls",worker_calls);field("register_errors",regs);field("last_errors",last);
 field("local_errors",errors);field("pointer_errors",pointer_errors);field("stack_errors",stack_errors);
 field("driver_sp",reinterpret_cast<u64>(tasks[0].sp));field("worker_sp",reinterpret_cast<u64>(tasks[1].sp));
 field("first_worker_sp",first);field("frame_bytes",sizeof(Frame));text("\n");
 if(errors || pointer_errors || stack_errors || regs || last){text("PX3_SWITCH_FAILED\n");asm volatile("hlt");for(;;){}}
}
asm(R"(
.text
.global native_switch
.type native_switch,@function
native_switch:
 pushq %rbp
 pushq %rbx
 pushq %r12
 pushq %r13
 pushq %r14
 pushq %r15
 movq %rsp,(%rdi)
 movq %rdi,%rax
 movq (%rsi),%rsp
 popq %r15
 popq %r14
 popq %r13
 popq %r12
 popq %rbx
 popq %rbp
 ret
.size native_switch,.-native_switch
.global compiled_switch
.type compiled_switch,@function
compiled_switch:
 pushq %rbp
 pushq %rbx
 pushq %r12
 pushq %r13
 pushq %r14
 pushq %r15
 movq %rsp,%rdx
 subq $8,%rsp
 call prepare_transfer
 movq %rax,%rsp
 movq %rdx,%rax
 popq %r15
 popq %r14
 popq %r13
 popq %r12
 popq %rbx
 popq %rbp
 ret
.size compiled_switch,.-compiled_switch
.global checked_switch
.type checked_switch,@function
checked_switch:
 pushq %rbp
 pushq %rbx
 pushq %r12
 pushq %r13
 pushq %r14
 pushq %r15
 subq $24,%rsp
 movq %rdi,0(%rsp)
 movq %rsi,8(%rsp)
 movq 8(%rdi),%r10
 movabsq $0xbfbfbfbf00000000,%rbp
 addq %r10,%rbp
 movabsq $0xbbbbbbbb00000000,%rbx
 addq %r10,%rbx
 movabsq $0x1212121200000000,%r12
 addq %r10,%r12
 movabsq $0x1313131300000000,%r13
 addq %r10,%r13
 movabsq $0x1414141400000000,%r14
 addq %r10,%r14
 movabsq $0x1515151500000000,%r15
 addq %r10,%r15
 call *%rdx
 movq 0(%rsp),%rdi
 cmpq 8(%rsp),%rax
 je 1f
 incq 24(%rdi)
1:
 movq 8(%rdi),%r10
 movabsq $0xbfbfbfbf00000000,%r11
 addq %r10,%r11
 cmpq %r11,%rbp
 je 2f
 incq 16(%rdi)
2:
 movabsq $0xbbbbbbbb00000000,%r11
 addq %r10,%r11
 cmpq %r11,%rbx
 je 3f
 incq 16(%rdi)
3:
 movabsq $0x1212121200000000,%r11
 addq %r10,%r11
 cmpq %r11,%r12
 je 4f
 incq 16(%rdi)
4:
 movabsq $0x1313131300000000,%r11
 addq %r10,%r11
 cmpq %r11,%r13
 je 5f
 incq 16(%rdi)
5:
 movabsq $0x1414141400000000,%r11
 addq %r10,%r11
 cmpq %r11,%r14
 je 6f
 incq 16(%rdi)
6:
 movabsq $0x1515151500000000,%r11
 addq %r10,%r11
 cmpq %r11,%r15
 je 7f
 incq 16(%rdi)
7:
 incq 32(%rdi)
 addq $24,%rsp
 popq %r15
 popq %r14
 popq %r13
 popq %r12
 popq %rbx
 popq %rbp
 ret
.size checked_switch,.-checked_switch
)");
extern "C" __attribute__((section(".entry"))) void _start() {
 text("PX3_SWITCH_SETUP stacks=2 cpus=1 interrupts=0 frame_bytes=56 saved_registers=6 rounds=11 roundtrips=20000\n");
 for(mode=0;mode<2;mode++){selected=mode?compiled_switch:native_switch;checked_run();}
 checking=false;
 for(unsigned round=0;round<11;round++)for(unsigned order=0;order<2;order++) {
  mode=(round+order)%2;selected=mode?compiled_switch:native_switch;initialize();
  for(unsigned i=0;i<2000;i++)selected(&tasks[0],&tasks[1]);
  u64 begin=clock();for(unsigned i=0;i<20000;i++)selected(&tasks[0],&tasks[1]);u64 elapsed=clock()-begin;
  text("PX3_SWITCH_TIME");field("round",round);field("mode",mode);field("roundtrips",20000);field("handovers",40000);field("ticks",elapsed);text("\n");
 }
 text("PX3_SWITCH_DONE checked_handovers=2048 timed_handovers=880000 failures=0\n");
 asm volatile("hlt");for(;;){}
}
