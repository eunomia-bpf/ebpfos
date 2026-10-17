// SPDX-License-Identifier: GPL-2.0
using u64 = unsigned long long;
using u32 = unsigned;
constexpr u64 KERNEL_SLOT=0x30000, USER_SLOT=0x60000, OTHER_PAGE=0x70000;
constexpr u64 CANARY=0xdedededededededeULL;
struct Cell {
 u64 calls, wrong_slot, user_stack, kernel_stack, context_errors;
 u64 gs_base, value, cr3, rsp, cs, scratch, scratch_value, canary_words;
};
static Cell cells[3];
static u64 before_user[64];
static u64 reuse_errors, comparisons;
static void out(char c) { asm volatile("outb %0,$0xe9" : : "a"(c)); }
static void text(const char *s) { while (*s) out(*s++); }
static void number(u64 n) {
 char b[24]; unsigned k=0; do {b[k++]=char('0'+n%10);n/=10;}while(n);
 while(k)out(b[--k]);
}
static void field(const char *s,u64 n) {text(" ");text(s);text("=");number(n);}
static void msr(u32 id,u64 value) {
 asm volatile("wrmsr" : : "c"(id),"a"(u32(value)),"d"(u32(value>>32)) : "memory");
}
static u64 gs_base() {
 u32 a,d;asm volatile("rdmsr" : "=a"(a),"=d"(d) : "c"(0xc0000101u));
 return (u64(d)<<32)|a;
}
extern "C" __attribute__((noinline)) void component(unsigned stage) {
 volatile u64 scratch[4];
 for(unsigned i=0;i<4;i++)scratch[i]=0x5151515151515100ULL+stage;
 asm volatile("" : : "m"(scratch) : "memory");
 Cell &c=cells[stage]; unsigned short cs;
 asm volatile("mov %%gs:0,%0; mov %%cr3,%1; mov %%rsp,%2; mov %%cs,%3"
  : "=r"(c.value),"=r"(c.cr3),"=r"(c.rsp),"=r"(cs) : : "memory");
 c.cs=cs;c.gs_base=gs_base();c.scratch=reinterpret_cast<u64>(&scratch[0]);
 c.scratch_value=scratch[0];c.wrong_slot+=c.value!=KERNEL_SLOT;
 c.user_stack+=c.scratch>=0x17f000&&c.scratch<0x180000;
 c.kernel_stack+=c.scratch>=0x1ef000&&c.scratch<0x1f0000;
 c.context_errors+=(cs&3)!=0 || c.cr3!=(stage==2?0x1000ULL:0x4000ULL) ||
                   c.gs_base!=(stage==0?USER_SLOT:KERNEL_SLOT);
 c.canary_words=0;
 auto *user=reinterpret_cast<volatile u64 *>(0x17fe00);
 for(unsigned i=0;i<64;i++)c.canary_words+=user[i]!=CANARY;
 c.calls++;
}
extern "C" void capture_user() {
 auto *user=reinterpret_cast<volatile u64 *>(0x17fe00);
 for(unsigned i=0;i<64;i++)before_user[i]=user[i];
}
extern "C" void compare_user() {
 auto *user=reinterpret_cast<volatile u64 *>(0x17fe00);
 for(unsigned i=0;i<64;i++)reuse_errors+=before_user[i]!=user[i];
 comparisons++;
}
extern "C" [[noreturn]] void report(u64 user_errors,u64 user_returns) {
 unsigned failures=user_errors!=0 || user_returns!=64 || comparisons!=64 || reuse_errors!=0;
 for(unsigned stage=0;stage<3;stage++) {
  const auto &c=cells[stage];
  failures+=c.calls!=64 || c.context_errors ||
    c.wrong_slot!=(stage==2?0ULL:64ULL) || c.user_stack!=(stage==2?0ULL:64ULL) ||
    c.kernel_stack!=(stage==2?64ULL:0ULL) || !c.canary_words;
  text("PX3_HANDOFF_CASE");field("stage",stage);field("calls",c.calls);
  field("wrong_slot",c.wrong_slot);field("user_stack",c.user_stack);field("kernel_stack",c.kernel_stack);
  field("context_errors",c.context_errors);field("gs_base",c.gs_base);field("value",c.value);
  field("cr3",c.cr3);field("rsp",c.rsp);field("cs",c.cs);field("scratch",c.scratch);
  field("scratch_value",c.scratch_value);field("canary_words",c.canary_words);text("\n");
 }
 text("PX3_HANDOFF_DONE");field("syscalls",64);field("components",192);field("user_returns",user_returns);
 field("user_errors",user_errors);field("comparisons",comparisons);field("user_changes_after_handoff",reuse_errors);
 field("failures",failures);text("\nPX3_DONE\n");
 asm volatile("hlt");for(;;){}
}
extern "C" void syscall_entry();
extern "C" void user_entry();
/* RCX/R11 hold the hardware return state; RSP, GS and CR3 still belong to
 * user entry. Callee-saved registers retain return state over native calls. */
asm(".text\n.global syscall_entry\n.type syscall_entry,@function\nsyscall_entry:\n"
 "mov %rsp,%r13\nmov %rcx,%r14\nmov %r11,%r15\ncmp $64,%rax\nje 9f\ncmp $65,%rax\nje 8f\n"
 "mov $0,%al\noutb %al,$0xea\nxor %edi,%edi\ncall component\n"
 "swapgs\nmov $1,%al\noutb %al,$0xea\nmov $1,%edi\ncall component\n"
 "mov $0x1000,%eax\nmov %rax,%cr3\nmov $0x1f0000,%rsp\n"
 "mov $2,%al\noutb %al,$0xea\ncall capture_user\nmov $2,%edi\ncall component\ncall compare_user\n"
 "mov $0x4000,%eax\nmov %rax,%cr3\nswapgs\nmov %r13,%rsp\nmov %r14,%rcx\nmov %r15,%r11\nmov $0x1234,%eax\nsysretq\n"
 "8: mov $1,%edi\njmp 10f\n9: xor %edi,%edi\n10: mov %r12,%rsi\n"
 "mov $0x1000,%eax\nmov %rax,%cr3\nswapgs\nmov $0x1f0000,%rsp\ncall report\nhlt\n"
 ".size syscall_entry,.-syscall_entry\n"
 ".global user_entry\n.type user_entry,@function\nuser_entry:\nxor %r12d,%r12d\n"
 "1: mov $0x17fe00,%edi\nmov $64,%ecx\nmovabs $0xdededededededede,%rax\nrep stosq\nxor %eax,%eax\nsyscall\n"
 "cmp $0x1234,%rax\njne 8f\nmov %cs,%ax\ncmp $0x23,%ax\njne 8f\n"
 "cmp $0x180000,%rsp\njne 8f\nmov %gs:0,%rax\ncmp $0x60000,%rax\njne 8f\n"
 "inc %r12d\ncmp $64,%r12d\njne 1b\nmov $64,%eax\nsyscall\nud2\n"
 "8: mov $65,%eax\nsyscall\nud2\n.size user_entry,.-user_entry\n");
extern "C" __attribute__((section(".entry"))) void _start() {
 *reinterpret_cast<volatile u64 *>(KERNEL_SLOT)=KERNEL_SLOT;
 *reinterpret_cast<volatile u64 *>(USER_SLOT)=USER_SLOT;
 *reinterpret_cast<volatile u64 *>(OTHER_PAGE)=OTHER_PAGE;
 msr(0xc0000081u,0x0013000800000000ULL); // STAR: kernel CS/SS, SYSRET user selectors.
 msr(0xc0000082u,reinterpret_cast<u64>(syscall_entry));
 msr(0xc0000084u,512|1024); // Clear IF/DF on SYSCALL.
 msr(0xc0000101u,USER_SLOT);msr(0xc0000102u,KERNEL_SLOT);
 asm volatile("mov $0x4000,%%eax; mov %%rax,%%cr3; pushq $0x1b; pushq $0x180000;"
  "pushq $2; pushq $0x23; pushq %0; iretq" : : "r"(user_entry) : "rax","memory");
 __builtin_unreachable();
}
