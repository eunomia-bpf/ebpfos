// SPDX-License-Identifier: GPL-2.0
using u64=unsigned long long;using u32=unsigned;
extern "C" { volatile unsigned delivered, depth; }
static unsigned mode,trial,max_depth,faults,failures,changed_words,frame_changed,hardware_changed,outer_depth;
static u64 before[20],fault_rip,fault_rsp;
struct Cell { u64 scratch,saved_rsp,saved_rip,saved_cs,flags,sequence,intact; };
static Cell cells[2];
static void out(char c){asm volatile("outb %0,$0xe9"::"a"(c));}
static void text(const char*s){while(*s)out(*s++);}
static void number(u64 n){char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static void field(const char*s,u64 n){text(" ");text(s);text("=");number(n);}
static void record(const char*s){text("PX3_EXC_");text(s);field("mode",mode);field("trial",trial);}
extern "C" [[noreturn]] void finish();
extern "C" void nmi_entry();extern "C" void fault_entry();
extern "C" __attribute__((noinline)) void fault_body(u64 saved_rsp,u64 saved_rip){
 faults++;fault_rsp=saved_rsp;fault_rip=saved_rip;
 // Queue a real NMI while the outer NMI remains active and hardware-blocked.
 asm volatile("outb %0,$0xeb"::"a"(static_cast<unsigned char>(0)):"memory");
}
extern "C" __attribute__((noinline)) void nmi_body(u64 saved_rsp,u64 saved_rip,u64 frame){
 unsigned sequence=++delivered;++depth;if(depth>max_depth)max_depth=depth;
 if(sequence>2){failures++;finish();}
 volatile u64 scratch[4];u64 tag=0x5151515151510000ULL+sequence;
 for(unsigned i=0;i<4;i++)scratch[i]=tag+i;
 Cell&c=cells[sequence-1];c.sequence=sequence;c.saved_rsp=saved_rsp;c.saved_rip=saved_rip;
 auto*saved=reinterpret_cast<volatile u64*>(frame);c.saved_cs=saved[16];
 c.scratch=reinterpret_cast<u64>(&scratch[0]);asm volatile("pushfq;pop %0":"=r"(c.flags)::"memory");
 if(sequence==1){
  // Preserve the 15 saved registers plus the five-word hardware frame in globals.
  for(unsigned i=0;i<20;i++)before[i]=saved[i];
  if(mode)*reinterpret_cast<volatile u64*>(0xb000+36)=0x1d0000;
  asm volatile("ud2":::"memory");
  // Execution resumes here after #UD's IRETQ and the nested NMI's IRETQ.
  asm volatile("outb %0,$0xed"::"a"(static_cast<unsigned char>(0)):"memory");
  for(unsigned i=0;i<4;i++)changed_words+=scratch[i]!=tag+i;
  c.intact=changed_words==0;
  for(unsigned i=0;i<20;i++){frame_changed+=saved[i]!=before[i];if(i>=15)hardware_changed+=saved[i]!=before[i];}
  outer_depth=depth;
  failures+=delivered!=2||faults!=1||depth!=1||max_depth!=2||
   changed_words!=(mode?0u:4u)||(mode?frame_changed!=0:hardware_changed<2)||!cells[1].intact||
   cells[1].saved_rsp!=fault_rsp||cells[1].saved_rip!=fault_rip+2;
  finish();
 }
 c.intact=1;for(unsigned i=0;i<4;i++)c.intact&=scratch[i]==tag+i;
 failures+=!c.intact||depth!=2||c.saved_cs!=8||(c.flags&(512|1024));
 --depth;
}
extern "C" [[noreturn]] void report(){
 for(unsigned ordinal=0;ordinal<2;ordinal++){
  const auto&c=cells[ordinal];record("BODY");field("ordinal",ordinal);field("sequence",c.sequence);
  field("scratch",c.scratch);field("saved_rsp",c.saved_rsp);field("saved_rip",c.saved_rip);field("saved_cs",c.saved_cs);
  field("flags",c.flags);field("intact",c.intact);text("\n");
 }
 record("DONE");field("delivered",delivered);field("faults",faults);field("max_depth",max_depth);
 field("outer_depth",outer_depth);field("changed_words",changed_words);field("frame_changed",frame_changed);
 field("hardware_changed",hardware_changed);field("fault_rsp",fault_rsp);field("fault_rip",fault_rip);
 field("failures",failures);text("\nPX3_DONE\n");asm volatile("hlt");for(;;){}
}
// The corrupted outer frame is deliberately never used for return in either mode.
asm(".text\n.global finish\n.type finish,@function\nfinish:\nmov $0x1f0000,%rsp\ncall report\nhlt\n.size finish,.-finish\n"
 ".macro save\npush %rax\npush %rbx\npush %rcx\npush %rdx\npush %rsi\npush %rdi\npush %rbp\n"
 "push %r8\npush %r9\npush %r10\npush %r11\npush %r12\npush %r13\npush %r14\npush %r15\n.endm\n"
 ".macro restore\npop %r15\npop %r14\npop %r13\npop %r12\npop %r11\npop %r10\npop %r9\npop %r8\n"
 "pop %rbp\npop %rdi\npop %rsi\npop %rdx\npop %rcx\npop %rbx\npop %rax\n.endm\n"
 ".global nmi_entry\n.type nmi_entry,@function\nnmi_entry:\nsave\nmov %rsp,%rbx\n"
 "mov 144(%rbx),%rdi\nmov 120(%rbx),%rsi\nmov %rbx,%rdx\nand $-16,%rsp\ncld\ncall nmi_body\n"
 "mov %rbx,%rsp\nrestore\npush %rax\nxor %eax,%eax\noutb %al,$0xec\npop %rax\niretq\n.size nmi_entry,.-nmi_entry\n"
 ".global fault_entry\n.type fault_entry,@function\nfault_entry:\nsave\nmov %rsp,%rbx\n"
 "mov 144(%rbx),%rdi\nmov 120(%rbx),%rsi\nand $-16,%rsp\ncld\ncall fault_body\n"
 "addq $2,120(%rbx)\nmov %rbx,%rsp\nrestore\npush %rax\nxor %eax,%eax\noutb %al,$0xee\npop %rax\niretq\n.size fault_entry,.-fault_entry\n");
struct __attribute__((packed)) Gate{unsigned short low,selector;unsigned char ist,type;unsigned short middle;u32 high,zero;};
struct __attribute__((packed)) Descriptor{unsigned short limit;u64 base;};
extern "C" __attribute__((section(".entry"))) void _start(){
 mode=*reinterpret_cast<volatile unsigned*>(0x60000);trial=*reinterpret_cast<volatile unsigned*>(0x60004);
 *reinterpret_cast<volatile u64*>(0xb000+36)=0x1e0000;
 *reinterpret_cast<volatile u64*>(0xb000+44)=0x1c0000;
 *reinterpret_cast<volatile unsigned short*>(0xb000+102)=104;
 unsigned short selector=0x28;asm volatile("ltr %0"::"r"(selector):"memory");
 auto*idt=reinterpret_cast<Gate*>(0x9000);
 auto gate=[&](unsigned vector,u64 handler,unsigned char ist){
  idt[vector]=Gate{static_cast<unsigned short>(handler),8,ist,0x8e,static_cast<unsigned short>(handler>>16),u32(handler>>32),0};
 };
 gate(2,reinterpret_cast<u64>(nmi_entry),1);gate(6,reinterpret_cast<u64>(fault_entry),2);
 Descriptor descriptor{4095,0x9000};asm volatile("lidt %0;cli;cld"::"m"(descriptor):"memory");
 asm volatile("outb %0,$0xea"::"a"(static_cast<unsigned char>(0)):"memory");
 failures++;finish();
}
