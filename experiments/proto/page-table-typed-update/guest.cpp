// SPDX-License-Identifier: GPL-2.0
using u64=unsigned long long;
struct Pte {u64 bits;};
constexpr u64 A=0xaaaaaaaa11111111ULL,B=0xbbbbbbbb22222222ULL,W=0xcccccccc33333333ULL;
static auto *leaf=reinterpret_cast<volatile Pte *>(0x4000+0x140*8);
static auto *alias=reinterpret_cast<volatile u64 *>(0x140000);
static auto *direct_a=reinterpret_cast<volatile u64 *>(0x160000);
static auto *direct_b=reinterpret_cast<volatile u64 *>(0x170000);
static void out(char c){asm volatile("outb %0,$0xe9"::"a"(c));}
static void text(const char *s){while(*s)out(*s++);}
static void number(u64 n){char b[24];unsigned k=0;do{b[k++]=char('0'+n%10);n/=10;}while(n);while(k)out(b[--k]);}
static void field(const char*s,u64 n){text(" ");text(s);text("=");number(n);}
static u64 clock(){unsigned a,d;asm volatile("lfence;rdtsc;lfence":"=a"(a),"=d"(d)::"memory");return (u64(d)<<32)|a;}
static __attribute__((always_inline)) inline void set_pte(volatile Pte *p,Pte value){p->bits=value.bits;}
static inline void invlpg(){asm volatile("invlpg (%0)"::"r"(alias):"memory");}
struct Answer {u64 warm,value,pte;};
__attribute__((noinline)) static Answer compiled_update(unsigned flush){
 u64 warm=*alias;*alias=warm;
 set_pte(leaf,{0x170003});asm volatile("mfence":::"memory");if(flush)invlpg();
 u64 value=*alias;*alias=W;asm volatile("mfence":::"memory");u64 pte=leaf->bits;
 set_pte(leaf,{0x160003});asm volatile("mfence":::"memory");invlpg();return {warm,value,pte};
}
__attribute__((noinline)) static Answer native_update(unsigned flush){
 u64 warm,value,pte;asm volatile(
 "movq (%[address]),%[warm]\n\tmovq %[warm],(%[address])\n\t"
 "movq $0x170003,(%[leaf])\n\tmfence\n\ttestl %[flush],%[flush]\n\tjz 1f\n\tinvlpg (%[address])\n1:\n\t"
 "movq (%[address]),%[value]\n\tmovq %[write],(%[address])\n\tmfence\n\tmovq (%[leaf]),%[pte]\n\t"
 "movq $0x160003,(%[leaf])\n\tmfence\n\tinvlpg (%[address])"
 :[warm]"=&r"(warm),[value]"=&r"(value),[pte]"=&r"(pte)
 :[address]"r"(alias),[leaf]"r"(leaf),[flush]"r"(flush),[write]"r"(W):"memory","cc");return {warm,value,pte};
}
extern "C" __attribute__((section(".entry"))) void _start(){
 text("PX3_PTE_SETUP cpus=1 iterations=256 modes=2 flushes=2 pte_address=18944 alias=1310720 pfn_a=352 pfn_b=368\n");
 u64 errors=0;
 for(unsigned mode=0;mode<2;mode++)for(unsigned flush=0;flush<2;flush++)for(unsigned trial=0;trial<256;trial++){
  *direct_a=A;*direct_b=B;set_pte(leaf,{0x160003});invlpg();u64 begin=clock();
  Answer r=mode?compiled_update(flush):native_update(flush);u64 ticks=clock()-begin;
  u64 a=*direct_a,b=*direct_b;unsigned bad=r.warm!=A || (r.value!=A&&r.value!=B) ||
    !((a==W&&b==B)||(a==A&&b==W)) || (flush&&(r.value!=B||a!=A||b!=W)) || leaf->bits!=0x160003;
  errors+=bad;text("PX3_PTE_CASE");field("mode",mode);field("flush",flush);field("trial",trial);
  field("warm",r.warm);field("value",r.value);field("a",a);field("b",b);field("active_pte",r.pte);
  field("restored_pte",leaf->bits);field("stale_read",r.value==A);field("stale_store",a==W);field("ticks",ticks);field("errors",bad);text("\n");
 }
 text("PX3_PTE_DONE calls=1024 failures=");number(errors);text("\n");asm volatile("hlt");for(;;){}
}
