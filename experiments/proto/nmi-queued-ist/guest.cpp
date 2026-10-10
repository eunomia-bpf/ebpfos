// SPDX-License-Identifier: GPL-2.0
using u64=unsigned long long;using u32=unsigned;
extern "C" { volatile unsigned delivered, depth; }
static unsigned max_depth, failures;
struct Cell { u64 scratch, saved_rsp, saved_rip, saved_cs, flags, sequence, seen_after_queue, intact; };
static Cell cells[64][2];
static void out(char c){asm volatile("outb %0,$0xe9"::"a"(c));}
static void text(const char*s){while(*s)out(*s++);}
static void number(u64 n){char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static void field(const char*s,u64 n){text(" ");text(s);text("=");number(n);}
extern "C" void nmi_entry();extern "C" char nmi_end;
extern "C" __attribute__((noinline)) void nmi_body(u64 saved_rsp,u64 saved_rip,u64 saved_cs){
 unsigned sequence=++delivered, trial=(sequence-1)/2, ordinal=(sequence-1)%2;
 ++depth;if(depth>max_depth)max_depth=depth;
 if(trial>=64){failures++;--depth;return;}
 volatile u64 scratch[4];u64 tag=0x5151515151510000ULL+sequence;
 for(unsigned i=0;i<4;i++)scratch[i]=tag+i;
 Cell&c=cells[trial][ordinal];c.sequence=sequence;c.saved_rsp=saved_rsp;c.saved_rip=saved_rip;c.saved_cs=saved_cs;
 c.scratch=reinterpret_cast<u64>(&scratch[0]);asm volatile("pushfq;pop %0":"=r"(c.flags)::"memory");
 if(!ordinal){
  // The host queues another actual NMI while these words are live on IST1.
  asm volatile("outb %0,$0xeb"::"a"(static_cast<unsigned char>(sequence)):"memory");
  for(unsigned i=0;i<64;i++)asm volatile(""::"m"(scratch):"memory");
  c.seen_after_queue=delivered;
 }
 c.intact=1;for(unsigned i=0;i<4;i++)c.intact&=scratch[i]==tag+i;
 failures+=!c.intact || depth!=1 || (c.flags&(512|1024)) || saved_cs!=8 ||
  c.scratch<0x1df000 || c.scratch>=0x1e0000 || (!ordinal&&c.seen_after_queue!=sequence);
 --depth;
}
asm(".text\n.global nmi_entry\n.type nmi_entry,@function\nnmi_entry:\n"
 "push %rax\npush %rbx\npush %rcx\npush %rdx\npush %rsi\npush %rdi\npush %rbp\n"
 "push %r8\npush %r9\npush %r10\npush %r11\npush %r12\npush %r13\npush %r14\npush %r15\n"
 "mov %rsp,%rbx\nmov 144(%rbx),%rdi\nmov 120(%rbx),%rsi\nmov 128(%rbx),%rdx\n"
 "and $-16,%rsp\ncld\ncall nmi_body\nmov %rbx,%rsp\n"
 "pop %r15\npop %r14\npop %r13\npop %r12\npop %r11\npop %r10\npop %r9\npop %r8\n"
 "pop %rbp\npop %rdi\npop %rsi\npop %rdx\npop %rcx\npop %rbx\npop %rax\n"
 // Observe hardware blocking at the actual tail, after the C++ body has returned.
 "push %rax\nmov delivered(%rip),%eax\noutb %al,$0xec\npop %rax\niretq\n"
 ".global nmi_end\nnmi_end:\n.size nmi_entry,.-nmi_entry\n");
struct __attribute__((packed)) Gate{unsigned short low,selector;unsigned char ist,type;unsigned short middle;u32 high,zero;};
struct __attribute__((packed)) Descriptor{unsigned short limit;u64 base;};
extern "C" __attribute__((section(".entry"))) void _start(){
 *reinterpret_cast<volatile u64*>(0xb000+36)=0x1e0000;
 *reinterpret_cast<volatile unsigned short*>(0xb000+102)=104;
 unsigned short selector=0x28;asm volatile("ltr %0"::"r"(selector):"memory");
 auto*idt=reinterpret_cast<Gate*>(0x9000);u64 handler=reinterpret_cast<u64>(nmi_entry);
 idt[2]=Gate{static_cast<unsigned short>(handler),8,1,0x8e,static_cast<unsigned short>(handler>>16),u32(handler>>32),0};
 Descriptor descriptor{4095,0x9000};asm volatile("lidt %0;cli;cld"::"m"(descriptor):"memory");
 for(unsigned trial=0;trial<64;trial++){
  asm volatile("outb %0,$0xea"::"a"(static_cast<unsigned char>(trial)):"memory");
  unsigned spins=0;while(delivered!=2*(trial+1)&&spins<100000){asm volatile("pause":::"memory");spins++;}
  failures+=delivered!=2*(trial+1)||depth!=0;
  asm volatile("outb %0,$0xed"::"a"(static_cast<unsigned char>(trial)):"memory");
  if(delivered!=2*(trial+1))break;
 }
 unsigned same_scratch=0, same_rsp=0, same_rip=0, second_in_handler=0, intact=0;
 for(unsigned trial=0;trial<64;trial++){
  const auto&a=cells[trial][0];const auto&b=cells[trial][1];
  same_scratch+=a.scratch==b.scratch;same_rsp+=a.saved_rsp==b.saved_rsp;same_rip+=a.saved_rip==b.saved_rip;
  second_in_handler+=b.saved_rip>=handler&&b.saved_rip<reinterpret_cast<u64>(&nmi_end);
  for(unsigned ordinal=0;ordinal<2;ordinal++){
   const auto&c=cells[trial][ordinal];intact+=c.intact;
   text("PX3_QUEUE_BODY");field("trial",trial);field("ordinal",ordinal);field("sequence",c.sequence);
   field("scratch",c.scratch);field("saved_rsp",c.saved_rsp);field("saved_rip",c.saved_rip);field("saved_cs",c.saved_cs);
   field("flags",c.flags);field("seen_after_queue",c.seen_after_queue);field("intact",c.intact);text("\n");
  }
 }
 failures+=delivered!=128||max_depth!=1;
 text("PX3_QUEUE_DONE");field("trials",64);field("delivered",delivered);field("max_depth",max_depth);
 field("same_scratch",same_scratch);field("same_rsp",same_rsp);field("same_rip",same_rip);
 field("second_in_handler",second_in_handler);field("intact",intact);field("failures",failures);text("\nPX3_DONE\n");
 asm volatile("hlt");for(;;){}
}
