/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Exercise a direct, mutable call site with the native eight-argument ABI.
 * The key and site are allocated together by the existing NativeSequence
 * section loader. No static-call trampoline is emitted. */
typedef long (*target_type)(long,long,long,long,long,long,long,long);
extern void __static_call_update(void *,void *,void *) __attribute__((section(".ksyms")));
#ifdef SOURCE_LOGICAL_STATIC_CALLS
#define source_static_key __SCK__source_control
extern long __SCT__source_control(long,long,long,long,long,long,long,long) __attribute__((section(".ksyms")));
#endif

__attribute__((noinline,used)) static long first(long a,long b,long c,long d,
                                               long e,long f,long g,long h)
{
 return a+3*b+5*c+7*d+11*e+13*f+17*g+19*h;
}
__attribute__((noinline,used)) static long second(long a,long b,long c,long d,
                                                long e,long f,long g,long h)
{
 return a+3*b+5*c+7*d+11*e+13*f+17*g+19*h+1009;
}
target_type volatile first_target=first,second_target=second;
#ifdef SOURCE_SHARED_STATIC_CALLS
long observed[8];
#ifdef SOURCE_GENERATED_STATIC_DATA
struct static_call_key {target_type func;unsigned long type;};
struct static_call_key source_static_key={first,1};
struct source_record {long values[2];long *pointer;};
struct source_record source_record={{9,13},&source_record.values[1]};
void *source_key_pointer=&source_static_key;
void *source_key_offset=&source_static_key.type;
#else
unsigned long native_addresses[1] __attribute__((section(".data.native_addrs")))={0};
extern long source_static_key[2];
void *source_key_pointer=source_static_key;
void *source_key_offset=&source_static_key[1];
const char native_exports[] __attribute__((section(".BPF.native_exports"),used))=
 "source_native_init\0source_static_key";

__attribute__((section("syscall"))) int source_native_init(void *ctx)
{
 void *key;(void)ctx;
 __asm__ volatile(".pushsection .data.source_static_call,\"aw\"\n\t.balign 8\n\t"
                  ".global source_static_key\n\tsource_static_key: .quad 0\n\t.quad 1\n\t"
                  ".popsection\n\tleaq source_static_key(%%rip),%0"
                  : "=r"(key) : : "memory");
 native_addresses[0]=(unsigned long)key;
 return 0;
}
#endif
#else
long observed[5];
#endif

__attribute__((always_inline)) static inline long bound(long a,long b,long c,long d,
                                                       long e,long f,long g,long h)
{
#ifdef SOURCE_LOGICAL_STATIC_CALLS
 return __SCT__source_control(a,b,c,d,e,f,g,h);
#else
 register long r8 __asm__("r8")=e;
 register long r9 __asm__("r9")=f;
 long result;
 __asm__ volatile("pushq %[h]\n\tpushq %[g]\n\t"
                  "1: call __static_call_return0\n\t"
                  ".pushsection .static_call_sites,\"aw\"\n\t"
                  ".balign 4\n\t.long 1b - .\n\t.long source_static_key - .\n\t"
                  ".popsection\n\taddq $16,%%rsp"
                  : "=a"(result),"+D"(a),"+S"(b),"+d"(c),"+c"(d),"+r"(r8),"+r"(r9)
                  : [g] "r"(g),[h] "r"(h)
                  : "r10","r11","memory","cc");
 return result;
#endif
}

__attribute__((section("syscall"))) int storage_probe(void *ctx)
{
 void *key;
 (void)ctx;
#ifdef SOURCE_GENERATED_STATIC_DATA
 __asm__ volatile("leaq %c1(%%rip),%0" : "=r"(key) : "i"(&source_static_key) : "memory");
 void *record;
 __asm__ volatile("leaq %c1(%%rip),%0" : "=r"(record) : "i"(&source_record) : "memory");
 if(record!=&source_record || source_record.values[0]!=9 || source_record.values[1]!=13 ||
    source_record.pointer!=&source_record.values[1] || source_static_key.func!=first)return 128;
 source_record.values[0]=42;
#elif defined(SOURCE_SHARED_STATIC_CALLS)
 __asm__ volatile("leaq source_static_key(%%rip),%0" : "=r"(key) : : "memory");
#else
 __asm__ volatile(".pushsection .data.source_static_call,\"aw\"\n\t.balign 8\n\t"
                  ".global source_static_key\n\tsource_static_key: .quad 0\n\t.quad 1\n\t"
                  ".popsection\n\tleaq source_static_key(%%rip),%0"
                  : "=r"(key) : : "memory");
#endif
 /* Direct calls retain both private subprograms for the ordinary JIT. The
  * data initializer supplies their actual callable addresses after loading. */
 observed[0]=first(1,2,3,4,5,6,7,8);
 observed[1]=second(1,2,3,4,5,6,7,8);
 __static_call_update(key,0,(void *)first_target);
 observed[2]=bound(1,2,3,4,5,6,7,8);
 __static_call_update(key,0,(void *)second_target);
 observed[3]=bound(1,2,3,4,5,6,7,8);
 __static_call_update(key,0,(void *)first_target);
 observed[4]=bound(1,2,3,4,5,6,7,8);
 int pointers=0;
#ifdef SOURCE_SHARED_STATIC_CALLS
 pointers=((source_key_pointer!=key)<<5) | ((source_key_offset!=(char *)key+8)<<6);
#endif
 return pointers | (observed[0]!=454) | ((observed[1]!=1463)<<1) |
        ((observed[2]!=454)<<2) | ((observed[3]!=1463)<<3) |
        ((observed[4]!=454)<<4);
}
#ifdef SOURCE_SHARED_STATIC_CALLS
__attribute__((section("syscall"))) int storage_peer(void *ctx)
{
 void *key;(void)ctx;
#ifdef SOURCE_GENERATED_STATIC_DATA
 __asm__ volatile("leaq %c1(%%rip),%0" : "=r"(key) : "i"(&source_static_key) : "memory");
 if(source_record.values[0]!=42 || source_record.values[1]!=13 ||
    source_record.pointer!=&source_record.values[1])return 128;
#else
 __asm__ volatile("leaq source_static_key(%%rip),%0" : "=r"(key) : : "memory");
#endif
 observed[5]=bound(1,2,3,4,5,6,7,8);
 __static_call_update(key,0,(void *)second_target);
 observed[6]=bound(1,2,3,4,5,6,7,8);
 __static_call_update(key,0,(void *)first_target);
 observed[7]=bound(1,2,3,4,5,6,7,8);
 return (observed[5]!=454) | ((observed[6]!=1463)<<1) | ((observed[7]!=454)<<2) |
        ((source_key_pointer!=key)<<5) | ((source_key_offset!=(char *)key+8)<<6);
}
#endif
char LICENSE[] __attribute__((section("license"),used))="GPL";
