// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef CASE
#define CASE 0
#endif
const unsigned char short_bytes[4] = {7,2,3,4};
const unsigned char long_bytes[8] = {7,2,3,4,5,6,7,8};
volatile unsigned choice;
#if CASE >= 28
static unsigned values[2] = {7, 9};
#if CASE == 30 || CASE == 31
#define RESULT_CONTRACT __attribute__((btf_decl_tag("ret:arg_or_null:1:0")))
#elif CASE == 32
#define RESULT_CONTRACT __attribute__((btf_decl_tag("ret:arg:1:0"),btf_decl_tag("ret:arg_or_null:1:0")))
#else
#define RESULT_CONTRACT
#endif
__attribute__((noinline)) RESULT_CONTRACT
const unsigned *nullable_result(unsigned pick, const unsigned *input
  __attribute__((btf_decl_tag("arg:nonnull"),btf_decl_tag("arg:readonly"))),
  const unsigned *other
  __attribute__((btf_decl_tag("arg:nonnull"),btf_decl_tag("arg:readonly"))))
{
#if CASE == 30
  return pick ? other : 0;
#elif CASE == 31 || CASE == 36
  return pick ? input + 1 : 0;
#else
  return pick ? input : 0;
#endif
}
SEC("syscall") int control(void *ctx)
{
#if CASE == 34
  const unsigned *input = (const unsigned *)short_bytes;
#else
  const unsigned *input = values;
#endif
  /* Keep the constant non-null call as a control for the unknown choice. */
  const unsigned *p = nullable_result(CASE == 37 ? choice : CASE != 29, input, &values[1]);
#if CASE == 33 || CASE == 37
  return *p;
#elif CASE == 34
  if (p) *(unsigned *)p = 11;
  return 0;
#elif CASE == 35
  return p ? p[2] : 0;
#else
  return p ? *p : *input + 1;
#endif
}
#elif CASE == 26 || CASE == 27
struct boolean_record { unsigned prefix; _Bool flag; };
__attribute__((noinline)) _Bool boolean_result(const struct boolean_record *p
 __attribute__((btf_decl_tag("arg:nonnull"),btf_decl_tag("arg:readonly"))))
{
 return p->flag;
}
SEC("syscall") int control(void *ctx)
{
 struct boolean_record object={.prefix=7,.flag=CASE-26};
 return boolean_result(&object);
}
#elif CASE >= 13
#define BORROWED __attribute__((btf_decl_tag("arg:nonnull"),btf_decl_tag("arg:readonly")))
#if CASE == 14 || CASE == 15 || CASE == 16 || CASE == 17 || CASE == 21 || CASE == 22
#define ARG_RESULT __attribute__((btf_decl_tag("ret:arg:0:1")))
#else
#define ARG_RESULT
#endif
__attribute__((noinline)) ARG_RESULT
const unsigned char *argument_result(const unsigned char *p BORROWED,const unsigned char *q BORROWED,unsigned n)
{
#if CASE == 14
 return q+1;
#elif CASE == 15
 return p+2;
#elif CASE == 16
 unsigned char local[2]={1,2};
 __asm__ volatile(""::"r"(local):"memory");
 return local+1;
#elif CASE == 17
 return 0;
#elif CASE == 21
 return n ? p+1 : q+1;
#elif CASE == 23
 return p-1;
#else
 return p+1;
#endif
}
#if CASE == 22
__attribute__((noinline,btf_decl_tag("ret:arg:0:1")))
const unsigned char *forward_argument(const unsigned char *p BORROWED,const unsigned char *q BORROWED,unsigned n)
{
 return argument_result(p,q,n);
}
#endif
#if CASE == 24
__attribute__((noinline))
const unsigned char *nullable_argument(const unsigned char *p
 __attribute__((btf_decl_tag("arg:readonly")))) {return p;}
#elif CASE == 20 || CASE == 25
#if CASE == 20
/* Same seventh argument and code as case 25, wrong declared displacement. */
__attribute__((btf_decl_tag("ret:arg:6:2")))
#endif
__attribute__((noinline))
const unsigned char *stack_argument(unsigned long a,unsigned long b,unsigned long c,
 unsigned long d,unsigned long e,unsigned long f,const unsigned char *p BORROWED) {return p+1;}
#endif
SEC("syscall") int control(void *ctx)
{
 unsigned char a[4]={7,2,3,4},b[4]={8,5,6,9};
 const unsigned char *p;
#if CASE == 24
 p=nullable_argument(0);return p ? 0 : 7;
#elif CASE == 20 || CASE == 25
 p=stack_argument(1,2,3,4,5,6,a);
#elif CASE == 19
 p=argument_result(short_bytes,b,choice);
 *(unsigned char *)p=5;
#elif CASE == 22
 p=forward_argument(a,b,choice);
#elif CASE == 23
 p=argument_result(a+1,b,choice);
#elif CASE == 18
 p=argument_result(a+2,b,choice);
 return p[128];
#else
 p=argument_result(a,b,choice);
#endif
 return *p;
}
#else
#if CASE == 3
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:64")))
#elif CASE == 4 || CASE == 5 || CASE == 6 || CASE == 11 || CASE == 12
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:4")))
#elif CASE == 7
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:0")))
#elif CASE == 8
#define CONTRACT __attribute__((btf_decl_tag("ret:ro_mem:4"),btf_decl_tag("ret:ro_mem:8")))
#else
#define CONTRACT
#endif
#if CASE == 6
struct { __uint(type,BPF_MAP_TYPE_HASH); __uint(max_entries,1); __type(key,unsigned); __type(value,unsigned); } hash SEC(".maps");
#endif
#if CASE == 10
unsigned char mutable_bytes[4]={7,2,3,4};
#elif CASE == 11
struct lockval { struct bpf_spin_lock lock; unsigned payload; };
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1); __type(key,unsigned); __type(value,struct lockval); } managed SEC(".maps");
#endif
#if CASE == 12
struct { __uint(type,BPF_MAP_TYPE_ARRAY); __uint(max_entries,1); __uint(map_flags,BPF_F_WRONLY_PROG); __type(key,unsigned); __type(value,unsigned); } write_only SEC(".maps");
#endif
__attribute__((noinline)) CONTRACT const unsigned char *get_bytes(unsigned n)
{
 __asm__ volatile("" : : : "memory");
#if CASE == 3
 return short_bytes;
#elif CASE == 4
 return (const unsigned char *)8;
#elif CASE == 5
 unsigned char data[4]={7,2,3,4};
 __asm__ volatile("" : : "r"(data) : "memory");
 return data;
#elif CASE == 12
 unsigned key=0;
 const unsigned char *p=bpf_map_lookup_elem(&write_only,&key);
 return p ? p : short_bytes;
#elif CASE == 9
 return (const unsigned char *)(unsigned long)n;
#elif CASE == 10
 return mutable_bytes;
#elif CASE == 11
 unsigned key=0;
 struct lockval *v=bpf_map_lookup_elem(&managed,&key);
 return v ? (const unsigned char *)&v->payload : short_bytes;
#elif CASE == 6
 unsigned key=0;
 const unsigned char *p=bpf_map_lookup_elem(&hash,&key);
 return p ? p : short_bytes;
#else
 return n ? long_bytes : short_bytes;
#endif
}
#if CASE == 11
SEC("tc")
#else
SEC("syscall")
#endif
int control(void *ctx)
{
#if CASE == 0
 volatile unsigned char scratch[4096];
 __asm__ volatile("" : : "r"(scratch) : "memory");
 scratch[0]=7;
 scratch[4095]=7;
#endif
 const unsigned char *p=get_bytes(choice);
#if CASE == 3 || CASE == 4 || CASE == 5
 return 7;
#elif CASE == 1
 return p[4];
#elif CASE == 2
 *(unsigned char *)p=9;
 return p[0];
#elif CASE == 0
 return p[0]+scratch[0]+scratch[4095];
#else
 return p ? p[0] : 0;
#endif
}
#endif
char LICENSE[] SEC("license")="GPL";
