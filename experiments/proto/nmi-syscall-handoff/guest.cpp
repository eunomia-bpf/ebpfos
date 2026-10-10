// SPDX-License-Identifier: GPL-2.0
using u64=unsigned long long;using u32=unsigned;
constexpr u64 KERNEL=0x30000, USER=0x60000, OTHER=0x70000;
extern "C" { volatile unsigned mode, stage, delivered; }
struct Cell {
 u64 calls, wrong_slot, user_stack, kernel_stack, ist_stack, context_errors;
 u64 original_cr3, original_gs, saved_rsp, saved_cs, active_cr3, value, scratch;
};
static Cell cells[2][4];
static void out(char c){asm volatile("outb %0,$0xe9"::"a"(c));}
static void text(const char*s){while(*s)out(*s++);}
static void number(u64 n){char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static void field(const char*s,u64 n){text(" ");text(s);text("=");number(n);}
static void msr(u32 id,u64 value){asm volatile("wrmsr"::"c"(id),"a"(u32(value)),"d"(u32(value>>32)):"memory");}
extern "C" __attribute__((noinline)) void nmi_body(u64 original_cr3,u64 original_gs,u64 saved_rsp,u64 saved_cs){
 volatile u64 scratch[4];for(unsigned i=0;i<4;i++)scratch[i]=0x5151515151515100ULL+stage;
 asm volatile(""::"m"(scratch):"memory");
 Cell &c=cells[mode][stage];
 c.original_cr3=original_cr3;c.original_gs=original_gs;c.saved_rsp=saved_rsp;c.saved_cs=saved_cs;
 asm volatile("mov %%gs:0,%0;mov %%cr3,%1":"=r"(c.value),"=r"(c.active_cr3)::"memory");
 c.scratch=reinterpret_cast<u64>(&scratch[0]);
 c.wrong_slot+=c.value!=KERNEL;
 c.user_stack+=c.scratch>=0x17f000&&c.scratch<0x180000;
 c.kernel_stack+=c.scratch>=0x1ef000&&c.scratch<0x1f0000;
 c.ist_stack+=c.scratch>=0x1df000&&c.scratch<0x1e0000;
 c.context_errors+=(saved_cs&3)!=0 || original_cr3!=(stage<2?0x4000ULL:0x1000ULL) ||
  original_gs!=(stage==0?USER:KERNEL) || saved_rsp!=(stage<3?0x180000ULL:0x1f0000ULL) ||
  c.active_cr3!=(mode?0x1000ULL:original_cr3);
 c.calls++;delivered++;
}
extern "C" [[noreturn]] void report(u64 user_errors,u64 user_returns){
 unsigned failures=user_errors!=0||user_returns!=64||delivered!=256;
 unsigned wrong=0,user_scratch=0,ist_scratch=0;
 for(unsigned m=0;m<2;m++)for(unsigned s=0;s<4;s++){
  const auto&c=cells[m][s];
  failures+=c.calls!=32||c.context_errors||c.wrong_slot!=(!m&&s<2?32ULL:0ULL)||
   c.user_stack!=(!m&&s<3?32ULL:0ULL)||c.kernel_stack!=(!m&&s==3?32ULL:0ULL)||c.ist_stack!=(m?32ULL:0ULL);
  wrong+=c.wrong_slot;user_scratch+=c.user_stack;ist_scratch+=c.ist_stack;
  text("PX3_NEST_CASE");field("mode",m);field("stage",s);field("calls",c.calls);
  field("wrong_slot",c.wrong_slot);field("user_stack",c.user_stack);field("kernel_stack",c.kernel_stack);
  field("ist_stack",c.ist_stack);field("context_errors",c.context_errors);
  field("original_cr3",c.original_cr3);field("original_gs",c.original_gs);field("saved_rsp",c.saved_rsp);
  field("saved_cs",c.saved_cs);field("active_cr3",c.active_cr3);field("value",c.value);field("scratch",c.scratch);text("\n");
 }
 text("PX3_NEST_DONE");field("round_trips",64);field("delivered",delivered);field("user_returns",user_returns);
 field("wrong_slot",wrong);field("user_scratch",user_scratch);field("ist_scratch",ist_scratch);
 field("user_errors",user_errors);field("failures",failures);text("\nPX3_DONE\n");
 asm volatile("hlt");for(;;){}
}
extern "C" void nmi_entry();extern "C" void syscall_entry();extern "C" void user_entry();
asm(".text\n.global nmi_entry\n.type nmi_entry,@function\nnmi_entry:\n"
 "push %rax\npush %rbx\npush %rcx\npush %rdx\npush %rsi\npush %rdi\npush %rbp\n"
 "push %r8\npush %r9\npush %r10\npush %r11\npush %r12\npush %r13\npush %r14\npush %r15\n"
 "mov %rsp,%rbx\nmov %cr3,%r12\nmov $0xc0000101,%ecx\nrdmsr\nshl $32,%rdx\nor %rdx,%rax\nmov %rax,%r14\n"
 "xor %r13d,%r13d\ncmp $0x30000,%rax\nje 1f\nswapgs\nmov $1,%r13d\n1: cmpl $0,mode(%rip)\nje 2f\n"
 "mov $0x1000,%eax\nmov %rax,%cr3\n2: mov %r12,%rdi\nmov %r14,%rsi\nmov 144(%rbx),%rdx\nmov 128(%rbx),%rcx\n"
 "and $-16,%rsp\ncld\ncall nmi_body\nmov %r12,%cr3\ntest %r13d,%r13d\njz 3f\nswapgs\n3: mov %rbx,%rsp\n"
 "pop %r15\npop %r14\npop %r13\npop %r12\npop %r11\npop %r10\npop %r9\npop %r8\n"
 "pop %rbp\npop %rdi\npop %rsi\npop %rdx\npop %rcx\npop %rbx\npop %rax\niretq\n.size nmi_entry,.-nmi_entry\n"
 ".macro point p\nmovl $\\p,stage(%rip)\nmov mode(%rip),%eax\nshl $2,%eax\nadd $\\p,%eax\n"
 "mov delivered(%rip),%r10d\ninc %r10d\noutb %al,$0xea\ncmp delivered(%rip),%r10d\njne bad_entry\noutb %al,$0xeb\n.endm\n"
 ".global syscall_entry\n.type syscall_entry,@function\nsyscall_entry:\n"
 "mov %rsp,%r13\nmov %rcx,%r14\nmov %r11,%r15\ncmp $64,%rax\nje done_entry\ncmp $65,%rax\nje bad_entry\n"
 "mov mode(%rip),%eax\nmov %al,0x9024\npoint 0\nswapgs\npoint 1\n"
 "mov $0x1000,%eax\nmov %rax,%cr3\npoint 2\nmov $0x1f0000,%rsp\npoint 3\n"
 "mov $0x4000,%eax\nmov %rax,%cr3\nswapgs\nmov %r13,%rsp\nmov %r14,%rcx\nmov %r15,%r11\nmov $0x1234,%eax\nsysretq\n"
 "bad_entry: mov $1,%edi\njmp report_entry\ndone_entry: xor %edi,%edi\nreport_entry: mov %r12,%rsi\n"
 "mov $0x1000,%eax\nmov %rax,%cr3\nswapgs\nmov $0x1f0000,%rsp\ncall report\nhlt\n.size syscall_entry,.-syscall_entry\n"
 ".global user_entry\n.type user_entry,@function\nuser_entry:\nxor %r12d,%r12d\n"
 "1: mov %r12d,%eax\nshr $5,%eax\nmov %eax,mode(%rip)\nmov $0x17fe00,%edi\nmov $64,%ecx\nmovabs $0xdededededededede,%rax\nrep stosq\nxor %eax,%eax\nsyscall\n"
 "cmp $0x1234,%rax\njne 8f\nmov %cs,%ax\ncmp $0x23,%ax\njne 8f\ncmp $0x180000,%rsp\njne 8f\n"
 "mov %gs:0,%rax\ncmp $0x60000,%rax\njne 8f\ncmpl $0,mode(%rip)\nje 3f\n"
 "mov $0x17fe00,%edi\nmov $64,%ecx\nmovabs $0xdededededededede,%rax\nrepe scasq\njne 8f\n"
 "3: inc %r12d\ncmp $64,%r12d\njne 1b\nmov $64,%eax\nsyscall\nud2\n"
 "8: mov $65,%eax\nsyscall\nud2\n.size user_entry,.-user_entry\n");
struct __attribute__((packed)) Gate{unsigned short low,selector;unsigned char ist,type;unsigned short middle;u32 high,zero;};
struct __attribute__((packed)) Descriptor{unsigned short limit;u64 base;};
extern "C" __attribute__((section(".entry"))) void _start(){
 *reinterpret_cast<volatile u64*>(KERNEL)=KERNEL;*reinterpret_cast<volatile u64*>(USER)=USER;
 *reinterpret_cast<volatile u64*>(OTHER)=OTHER;
 // A 64-bit TSS: IST1 lives at offset 36; its shared mapping exists in both roots.
 *reinterpret_cast<volatile u64*>(0xb000+36)=0x1e0000;
 *reinterpret_cast<volatile unsigned short*>(0xb000+102)=104;
 unsigned short selector=0x28;asm volatile("ltr %0"::"r"(selector):"memory");
 auto*idt=reinterpret_cast<Gate*>(0x9000);u64 handler=reinterpret_cast<u64>(nmi_entry);
 idt[2]=Gate{static_cast<unsigned short>(handler),8,0,0x8e,static_cast<unsigned short>(handler>>16),u32(handler>>32),0};
 Descriptor descriptor{4095,0x9000};asm volatile("lidt %0;cli"::"m"(descriptor):"memory");
 msr(0xc0000081u,0x0013000800000000ULL);msr(0xc0000082u,reinterpret_cast<u64>(syscall_entry));
 msr(0xc0000084u,512|1024);msr(0xc0000101u,USER);msr(0xc0000102u,KERNEL);
 asm volatile("mov $0x4000,%%eax;mov %%rax,%%cr3;pushq $0x1b;pushq $0x180000;pushq $2;pushq $0x23;pushq %0;iretq"
  ::"r"(user_entry):"rax","memory");__builtin_unreachable();
}
