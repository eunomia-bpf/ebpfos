// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "stack_types.h"
#include <stdarg.h>
extern word native_stack_alignment(void) __ksym;
extern const struct stack_operations *stack_operations_get(void) __ksym;
#ifndef P_STACK_IMPORTS
const char hex_asc[17]="0123456789abcdef";
struct pt_regs;
extern word native_sleep_value(word) __ksym;
__attribute__((btf_decl_tag("component.target/native_sleep_context_callback")))
long __x64_sys_getpgid(const struct pt_regs *regs)
{ return native_sleep_value(100001); }
#endif
#ifdef P_STACK_IMPORTS
extern word compiled_va_unused(word,...) __ksym;
extern word compiled_va_gp(word,...) __ksym;
extern word compiled_va_byval(struct abi_wide,word,...) __ksym;
extern struct abi_wide compiled_va_result(word,...) __ksym;
extern word compiled_named32(int,unsigned,int,unsigned,int,unsigned,int,unsigned) __ksym;
extern word compiled_named32_forward(int) __ksym;
extern int compiled_int_result(int) __ksym;
extern struct abi_record3 compiled_record3(word) __ksym;
extern struct abi_record4 compiled_record4(word) __ksym;
extern struct abi_record11 compiled_record11(word) __ksym;
extern struct abi_record12 compiled_record12(word) __ksym;

extern word compiled_record_arg3(struct abi_record3) __ksym;
extern word compiled_record_arg4(struct abi_record4) __ksym;
extern word compiled_record_arg11(word,word,word,word,word,word,word,struct abi_record11) __ksym;
extern word compiled_record_arg12(word,word,word,word,word,word,word,struct abi_record12) __ksym;
extern word compiled_gap(struct abi_gap) __ksym;
extern word compiled_tail(struct abi_tail) __ksym;
extern word compiled_gap_stack(word,word,word,word,word,word,word,struct abi_gap) __ksym;
extern word compiled_tail_stack(word,word,word,word,word,word,word,struct abi_tail) __ksym;
extern union abi_union8 compiled_union8(union abi_union8) __ksym;
extern union abi_union16 compiled_union16(union abi_union16) __ksym;
extern union abi_union8 compiled_union8_stack(word,word,word,word,word,word,word,union abi_union8) __ksym;
extern union abi_union16 compiled_union16_stack(word,word,word,word,word,word,word,union abi_union16) __ksym;
extern struct abi_fields compiled_fields(struct abi_fields) __ksym;
extern struct abi_wide_fields compiled_wide_fields(struct abi_wide_fields) __ksym;
extern struct abi_fields compiled_fields_stack(word,word,word,word,word,word,word,struct abi_fields) __ksym;
extern struct abi_wide_fields compiled_wide_fields_stack(word,word,word,word,word,word,word,struct abi_wide_fields) __ksym;
extern signed char compiled_s8_result(int) __ksym;
extern unsigned char compiled_u8_result(int) __ksym;
extern short compiled_s16_result(int) __ksym;
extern unsigned short compiled_u16_result(int) __ksym;
extern _Bool compiled_bool_result(int) __ksym;

extern word compiled_subword(signed char a,unsigned char b,short c,unsigned short d,_Bool e,unsigned char f,signed char g,unsigned short h) __ksym;
extern word compiled_va_narrow(word,...) __ksym;
extern word compiled_va_narrow_stack(word,word,word,word,word,word,word,word,...) __ksym;
extern word compiled_va_stack(word,word,word,word,word,word,word,word,...) __ksym;
extern word compiled_int128_rollback(word,word,word,word,word,abi_u128,word) __ksym;
extern word compiled_pair_stack(word,word,word,word,word,word,word,struct abi_pair) __ksym;
extern word compiled_int128_stack(word,word,word,word,word,word,word,abi_u128) __ksym;
extern word compiled_aligned_stack(word,word,word,word,word,word,word,struct abi_aligned_pair) __ksym;
extern abi_u128 compiled_int128(abi_u128,abi_u128) __ksym;
extern word compiled_symbol_call(word) __ksym;
extern word compiled_symbol_choice(word) __ksym;
extern word compiled_ptr_fields(struct abi_ptr_fields,word) __ksym;
extern word compiled_ptr_fields_stack(word,word,word,word,word,word,word,struct abi_ptr_fields,word) __ksym;
extern word compiled_packed_input(struct abi_packed,word) __ksym;
extern word compiled_packed_input_stack(word,word,word,word,word,word,word,struct abi_packed,word) __ksym;
extern word compiled_empty_union_argument(union abi_empty_union,word) __ksym;
extern union abi_empty_union compiled_empty_union_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word) __ksym;
extern word compiled_empty_union_stack(word,word,word,word,word,word,word,union abi_empty_union,word) __ksym;
extern word compiled_empty_argument(struct abi_empty,word) __ksym;
extern struct abi_empty compiled_empty_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word) __ksym;
extern word compiled7(word,word,word,word,word,word,word) __ksym;
extern word compiled10(word,word,word,word,word,word,word,word,word,word) __ksym;
extern word compiled_byval(struct abi_wide,word) __ksym;
extern word compiled_rollback(word,word,word,word,word,struct abi_pair,word) __ksym;
extern struct abi_wide compiled_sret(word) __ksym;
extern word compiled_pairarg(struct abi_pair,word) __ksym;
extern struct abi_packed compiled_packed(word) __ksym;
extern struct abi_pair compiled_pair(word) __ksym;
extern word compiled_alignment(word) __ksym;
extern const char *compiled_pointer(word) __ksym;
extern void compiled_void(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word) __ksym;
#else
__attribute__((noinline)) word compiled_int128_rollback(word a,word b,word c,word d,word e,abi_u128 v,word z)
{return a*3+b*5+c*7+d*11+e*13+(word)v*17+(word)(v>>64)*19+z*23;}
__attribute__((noinline)) word compiled_pair_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_pair v)
{return a*3+b*5+c*7+d*11+e*13+f*17+g*19+v.lo*23+v.hi*29;}
__attribute__((noinline)) word compiled_int128_stack(word a,word b,word c,word d,word e,word f,word g,abi_u128 v)
{return a*3+b*5+c*7+d*11+e*13+f*17+g*19+(word)v*23+(word)(v>>64)*29;}
__attribute__((noinline)) word compiled_aligned_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_aligned_pair v)
{return a*3+b*5+c*7+d*11+e*13+f*17+g*19+v.lo*23+v.hi*29;}
__attribute__((noinline)) abi_u128 compiled_int128(abi_u128 a,abi_u128 b) {return a^(b<<7)^(b>>61);}
__attribute__((noinline)) word compiled_empty_union_argument(union abi_empty_union empty,word x) {return x*7+11;}
__attribute__((noinline)) union abi_empty_union compiled_empty_union_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word x)
{*out=x*7+11;return (union abi_empty_union){};}
__attribute__((noinline)) word compiled_empty_union_stack(word a,word b,word c,word d,word e,word f,word g,union abi_empty_union empty,word last)
{return a*3+b*5+c*7+d*11+e*13+f*17+g*19+last*23;}
__attribute__((noinline)) word compiled_empty_argument(struct abi_empty empty,word x) {return x*7+11;}
__attribute__((noinline)) struct abi_empty compiled_empty_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word x)
{*out=x*7+11;return (struct abi_empty){};}
__attribute__((noinline)) word compiled_va_unused(word x,...) {return x+17;}
__attribute__((noinline)) word compiled_va_narrow(word x,...) {
 va_list args;va_start(args,x);
 int a=va_arg(args,int);unsigned b=va_arg(args,unsigned);word c=va_arg(args,word);
 int d=va_arg(args,int);unsigned e=va_arg(args,unsigned);int f=va_arg(args,int);
 va_end(args);return x*3+(word)(long)a*5+(word)b*7+c*11+(word)(long)d*13+(word)e*17+(word)(long)f*19;
}
__attribute__((noinline)) word compiled_va_narrow_stack(word a,word b,word c,word d,word e,word f,word g,word h,...) {
 va_list args;va_start(args,h);
 int i=va_arg(args,int);unsigned j=va_arg(args,unsigned);word k=va_arg(args,word);
 va_end(args);return a*3+b*5+c*7+d*11+e*13+f*17+g*19+h*23+(word)(long)i*29+(word)j*31+k*37;
}
extern word native_packed_input(struct abi_packed,word) __ksym;
__attribute__((noinline)) word compiled_ptr_fields(struct abi_ptr_fields value,word x)
{return *value.data*3+(word)value.a*5+(word)value.b*7+x*11;}
__attribute__((noinline)) word compiled_ptr_fields_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_ptr_fields value,word x)
{return a*3+b*5+c*7+d*11+e*13+f*17+g*19+*value.data*3+(word)value.a*5+(word)value.b*7+x*11;}
__attribute__((noinline)) word compiled_packed_input(struct abi_packed value,word bias)
{return native_packed_input(value,bias)+13;}
__attribute__((noinline)) word compiled_packed_input_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_packed value,word last)
{return a*3+b*5+c*7+d*11+e*13+f*17+g*19+native_packed_input(value,last)+13;}
extern word native_word32_echo(int) __ksym;
extern word native_symbol_echo(int) __ksym;
extern word native_symbol_other(int) __ksym;
/* libbpf resolves a __ksym extern from the program's own BTF, and clang emits
   a FUNC extern only for a direct call. The four compiled_symbol_* entries use
   these two through a taken address, so without these two direct calls the
   externs are absent and the whole program fails to load with
   "failed to find BTF for extern 'native_symbol_echo'". */
__attribute__((noinline, used)) word compiled_symbol_direct(word x) {
 return native_symbol_echo((int)x)+native_symbol_other((int)x)*3;
}
__attribute__((noinline)) word compiled_symbol_call(word x) {
 __typeof__(&native_symbol_echo) volatile target=&native_symbol_echo;
 return target((int)x)+17;
}
__attribute__((noinline)) word compiled_symbol_choice(word x) {
 __typeof__(&native_symbol_echo) volatile target=x&1?&native_symbol_echo:&native_symbol_other;
 return target((int)x)+17;
}
__attribute__((noinline)) word compiled_field_call(word x) {
 __typeof__(&native_symbol_echo) target=stack_operations_get()->native_int;
 if(!target)return 0;return target((int)x)+17;
}
__attribute__((noinline)) word compiled_mixed_callx(word x) {
 __typeof__(&native_symbol_echo) target=x&1?&native_symbol_echo:stack_operations_get()->native_int;
 if(!target)return 0;return target((int)x)+17;
}

__attribute__((noinline)) word compiled_named32(int a,unsigned b __attribute__((btf_decl_tag("arg:max:4294967295"))),int c,unsigned d,int e,unsigned f,int g,unsigned h __attribute__((btf_decl_tag("arg:max:4294967295")))) {
 return (word)(long)a*3+(word)b*5+(word)(long)c*7+(word)d*11+(word)(long)e*13+(word)f*17+(word)(long)g*19+(word)h*23;
}
__attribute__((noinline)) word compiled_named32_forward(int x __attribute__((btf_decl_tag("arg:max:4294967295")))) {return native_word32_echo(x);}
extern struct abi_fields native_fields(struct abi_fields) __ksym;
__attribute__((noinline)) struct abi_fields compiled_fields(struct abi_fields value) {
 return native_fields(value);
}
extern struct abi_wide_fields native_wide_fields(struct abi_wide_fields) __ksym;
__attribute__((noinline)) struct abi_wide_fields compiled_wide_fields(struct abi_wide_fields value) {
 return native_wide_fields(value);
}
__attribute__((noinline)) struct abi_fields compiled_fields_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_fields value) {
 value.c+=a*3+b*5+c*7+d*11+e*13+f*17+g*19;
 return native_fields(value);
}
__attribute__((noinline)) struct abi_wide_fields compiled_wide_fields_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_wide_fields value) {
 value.c+=a*3+b*5+c*7+d*11+e*13+f*17+g*19;
 return native_wide_fields(value);
}
extern union abi_union8 native_union8(union abi_union8) __ksym;
__attribute__((noinline)) union abi_union8 compiled_union8(union abi_union8 value) {
 return native_union8(value);
}
extern union abi_union16 native_union16(union abi_union16) __ksym;
__attribute__((noinline)) union abi_union16 compiled_union16(union abi_union16 value) {
 return native_union16(value);
}
__attribute__((noinline)) union abi_union8 compiled_union8_stack(word a,word b,word c,word d,word e,word f,word g,union abi_union8 value) {
 value.bits+=a*3+b*5+c*7+d*11+e*13+f*17+g*19;
 return native_union8(value);
}
__attribute__((noinline)) union abi_union16 compiled_union16_stack(word a,word b,word c,word d,word e,word f,word g,union abi_union16 value) {
 value.pair.lo+=a*3+b*5+c*7+d*11+e*13+f*17+g*19;
 return native_union16(value);
}
extern word native_gap(struct abi_gap) __ksym;
__attribute__((noinline)) word compiled_gap(struct abi_gap value) {return value.value*3+native_gap(value);}
extern word native_tail(struct abi_tail) __ksym;
__attribute__((noinline)) word compiled_tail(struct abi_tail value) {return value.value*3+native_tail(value);}
__attribute__((noinline)) word compiled_gap_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_gap value) {return value.value*3+native_gap(value)+a*3+b*5+c*7+d*11+e*13+f*17+g*19;}
__attribute__((noinline)) word compiled_tail_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_tail value) {return value.value*3+native_tail(value)+a*3+b*5+c*7+d*11+e*13+f*17+g*19;}
extern word native_record_consume3(struct abi_record3) __ksym;
__attribute__((noinline)) word compiled_record_arg3(struct abi_record3 value) {
 word sum=0;for(unsigned i=0;i<3;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return sum+native_record_consume3(value);
}
extern word native_record_consume4(struct abi_record4) __ksym;
__attribute__((noinline)) word compiled_record_arg4(struct abi_record4 value) {
 word sum=0;for(unsigned i=0;i<4;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return sum+native_record_consume4(value);
}
extern word native_record_consume11(struct abi_record11) __ksym;
__attribute__((noinline)) word compiled_record_arg11(word a,word b,word c,word d,word e,word f,word g,struct abi_record11 value) {
 word sum=0;for(unsigned i=0;i<11;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return sum+native_record_consume11(value)+a*3+b*5+c*7+d*11+e*13+f*17+g*19;
}
extern word native_record_consume12(struct abi_record12) __ksym;
__attribute__((noinline)) word compiled_record_arg12(word a,word b,word c,word d,word e,word f,word g,struct abi_record12 value) {
 word sum=0;for(unsigned i=0;i<12;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return sum+native_record_consume12(value)+a*3+b*5+c*7+d*11+e*13+f*17+g*19;
}
extern struct abi_record3 native_record3(word) __ksym;
__attribute__((noinline)) struct abi_record3 compiled_record3(word x) {return native_record3(x);}
extern struct abi_record4 native_record4(word) __ksym;
__attribute__((noinline)) struct abi_record4 compiled_record4(word x) {return native_record4(x);}
extern struct abi_record11 native_record11(word) __ksym;
__attribute__((noinline)) struct abi_record11 compiled_record11(word x) {return native_record11(x);}
extern struct abi_record12 native_record12(word) __ksym;
__attribute__((noinline)) struct abi_record12 compiled_record12(word x) {return native_record12(x);}
extern int native_int_result(int) __ksym;
__attribute__((noinline)) int compiled_int_result(int x) {return native_int_result(x);}
extern signed char native_s8_result(int) __ksym;
__attribute__((noinline)) signed char compiled_s8_result(int x) {return native_s8_result(x);}
extern unsigned char native_u8_result(int) __ksym;
__attribute__((noinline)) unsigned char compiled_u8_result(int x) {return native_u8_result(x);}
extern short native_s16_result(int) __ksym;
__attribute__((noinline)) short compiled_s16_result(int x) {return native_s16_result(x);}
extern unsigned short native_u16_result(int) __ksym;
__attribute__((noinline)) unsigned short compiled_u16_result(int x) {return native_u16_result(x);}
extern _Bool native_bool_result(int) __ksym;
__attribute__((noinline)) _Bool compiled_bool_result(int x) {return native_bool_result(x);}

__attribute__((noinline)) word compiled_subword(signed char a,unsigned char b,short c,unsigned short d,_Bool e,unsigned char f,signed char g,unsigned short h) {return (word)(long)a*3+(word)b*5+(word)(long)c*7+(word)d*11+(word)e*13+(word)f*17+(word)(long)g*19+(word)h*23;}
__attribute__((noinline)) word compiled_va_byval(struct abi_wide value,word x,...) {
 va_list ap;va_start(ap,x);
 word a=va_arg(ap,word),b=va_arg(ap,word),c=va_arg(ap,word);
 word d=va_arg(ap,word),e=va_arg(ap,word),f=va_arg(ap,word);va_end(ap);
 return value.a*3+value.b*5+value.c*7+x*11+a*13+b*17+c*19+d*23+e*29+f*31;
}
__attribute__((noinline)) struct abi_wide compiled_va_result(word x,...) {
 va_list ap;va_start(ap,x);
 word a=va_arg(ap,word),b=va_arg(ap,word),c=va_arg(ap,word);
 word d=va_arg(ap,word),e=va_arg(ap,word),f=va_arg(ap,word);va_end(ap);
 return (struct abi_wide){x*3+a*5+b*7,c*11+d*13,e*17+f*19};
}
__attribute__((noinline)) word compiled_va_gp(word x,...) {
 va_list args;va_start(args,x);
 word a=va_arg(args,word),b=va_arg(args,word),c=va_arg(args,word);
 word d=va_arg(args,word),e=va_arg(args,word),f=va_arg(args,word);
 va_end(args);return x*3+a*5+b*7+c*11+d*13+e*17+f*19;
}
__attribute__((noinline)) word compiled_va_stack(word a,word b,word c,word d,word e,word f,word g,word h,...) {
 va_list args;va_start(args,h);
 word i=va_arg(args,word),j=va_arg(args,word),k=va_arg(args,word);
 va_end(args);return a*3+b*5+c*7+d*11+e*13+f*17+g*19+h*23+i*29+j*31+k*37;
}
__attribute__((noinline)) word compiled7(word a,word b,word c,word d,word e,word f,word g)
{ return a*3+b*5+c*7+d*11+e*13+f*17+g*19; }
__attribute__((noinline)) word compiled10(word a,word b,word c,word d,word e,
                                       word f,word g,word h,word i,word j)
{ return a*3+b*5+c*7+d*11+e*13+f*17+g*19+h*23+i*29+j*31; }
__attribute__((noinline)) word compiled_byval(struct abi_wide value,word input)
{ return value.a*3+value.b*5+value.c*7+input*11; }
__attribute__((noinline)) word compiled_rollback(word a,word b,word c,word d,word e,
                                               struct abi_pair value,word z)
{ return a*3+b*5+c*7+d*11+e*13+value.lo*17+value.hi*19+z*23; }
__attribute__((noinline)) struct abi_wide compiled_sret(word input)
{
 struct abi_wide value={input*3+7,input*5+11,input*13+17};
 return value;
}
__attribute__((noinline)) word compiled_pairarg(struct abi_pair value,word input)
{ return value.lo*3+value.hi*5+input*7; }
__attribute__((noinline)) struct abi_packed compiled_packed(word input)
{
 struct abi_packed value={(unsigned char)input,input*7+11};
 return value;
}
__attribute__((noinline)) const char *compiled_pointer(word x)
{ return hex_asc+4; }
__attribute__((noinline)) word compiled_alignment(word x)
{
 volatile word local __attribute__((aligned(16))) = x;
 return local+native_stack_alignment();
}
__attribute__((noinline)) struct abi_pair compiled_pair(word x)
{ return (struct abi_pair){x*3+7,x*5+11}; }
__attribute__((noinline)) void compiled_void(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word x)
{ *out=x*7+11; }
#endif
#ifdef P_STACK_INDIRECT
#define STACK_CALL(member,...) ({ \
 __typeof__(stack_operations_get()->member) fn=stack_operations_get()->member; \
 if(!fn)return 1;fn(__VA_ARGS__); })
#define compiled_int128_rollback(...) STACK_CALL(int128_rollback,__VA_ARGS__)
#define compiled_pair_stack(...) STACK_CALL(pair_stack,__VA_ARGS__)
#define compiled_int128_stack(...) STACK_CALL(int128_stack,__VA_ARGS__)
#define compiled_aligned_stack(...) STACK_CALL(aligned_stack,__VA_ARGS__)
#define compiled_int128(...) STACK_CALL(int128,__VA_ARGS__)
#define compiled_symbol_call(...) STACK_CALL(symbol_call,__VA_ARGS__)
#define compiled_symbol_choice(...) STACK_CALL(symbol_choice,__VA_ARGS__)
#define compiled_ptr_fields(...) STACK_CALL(ptr_fields,__VA_ARGS__)
#define compiled_ptr_fields_stack(...) STACK_CALL(ptr_fields_stack,__VA_ARGS__)
#define compiled_packed_input(...) STACK_CALL(packed_input,__VA_ARGS__)
#define compiled_packed_input_stack(...) STACK_CALL(packed_input_stack,__VA_ARGS__)
#define compiled_empty_union_argument(...) STACK_CALL(empty_union_argument,__VA_ARGS__)
#define compiled_empty_union_result(...) STACK_CALL(empty_union_result,__VA_ARGS__)
#define compiled_empty_union_stack(...) STACK_CALL(empty_union_stack,__VA_ARGS__)
#define compiled_empty_argument(...) STACK_CALL(empty_argument,__VA_ARGS__)
#define compiled_empty_result(...) STACK_CALL(empty_result,__VA_ARGS__)
#define compiled7(...) STACK_CALL(seven,__VA_ARGS__)
#define compiled10(...) STACK_CALL(ten,__VA_ARGS__)
#define compiled_byval(...) STACK_CALL(byval,__VA_ARGS__)
#define compiled_rollback(...) STACK_CALL(rollback,__VA_ARGS__)
#define compiled_sret(...) STACK_CALL(sret,__VA_ARGS__)
#define compiled_pairarg(...) STACK_CALL(pairarg,__VA_ARGS__)
#define compiled_packed(...) STACK_CALL(packed,__VA_ARGS__)
#define compiled_pair(...) STACK_CALL(pair,__VA_ARGS__)
#define compiled_void(...) STACK_CALL(write,__VA_ARGS__)
#define compiled_alignment(...) STACK_CALL(alignment,__VA_ARGS__)
#define compiled_pointer(...) STACK_CALL(pointer,__VA_ARGS__)
#define compiled_va_unused(...) STACK_CALL(va_unused,__VA_ARGS__)
#define compiled_va_gp(...) STACK_CALL(va_gp,__VA_ARGS__)
#define compiled_va_byval(...) STACK_CALL(va_byval,__VA_ARGS__)
#define compiled_va_result(...) STACK_CALL(va_result,__VA_ARGS__)
#define compiled_named32(...) STACK_CALL(named32,__VA_ARGS__)
#define compiled_named32_forward(...) STACK_CALL(named32_forward,__VA_ARGS__)
#define compiled_subword(...) STACK_CALL(subword,__VA_ARGS__)
#define compiled_int_result(...) STACK_CALL(int_result,__VA_ARGS__)
#define compiled_fields(...) STACK_CALL(fields32,__VA_ARGS__)
#define compiled_wide_fields(...) STACK_CALL(fields128,__VA_ARGS__)
#define compiled_fields_stack(...) STACK_CALL(fields32_stack,__VA_ARGS__)
#define compiled_wide_fields_stack(...) STACK_CALL(fields128_stack,__VA_ARGS__)
#define compiled_union8(...) STACK_CALL(union8,__VA_ARGS__)
#define compiled_union16(...) STACK_CALL(union16,__VA_ARGS__)
#define compiled_union8_stack(...) STACK_CALL(union8_stack,__VA_ARGS__)
#define compiled_union16_stack(...) STACK_CALL(union16_stack,__VA_ARGS__)
#define compiled_gap(...) STACK_CALL(noclass_gap,__VA_ARGS__)
#define compiled_tail(...) STACK_CALL(noclass_tail,__VA_ARGS__)
#define compiled_gap_stack(...) STACK_CALL(noclass_gap_stack,__VA_ARGS__)
#define compiled_tail_stack(...) STACK_CALL(noclass_tail_stack,__VA_ARGS__)
#define compiled_record_arg3(...) STACK_CALL(record_arg3,__VA_ARGS__)
#define compiled_record_arg4(...) STACK_CALL(record_arg4,__VA_ARGS__)
#define compiled_record_arg11(...) STACK_CALL(record_arg11,__VA_ARGS__)
#define compiled_record_arg12(...) STACK_CALL(record_arg12,__VA_ARGS__)
#define compiled_record3(...) STACK_CALL(record3,__VA_ARGS__)
#define compiled_record4(...) STACK_CALL(record4,__VA_ARGS__)
#define compiled_record11(...) STACK_CALL(record11,__VA_ARGS__)
#define compiled_record12(...) STACK_CALL(record12,__VA_ARGS__)

#define compiled_s8_result(...) STACK_CALL(s8_result,__VA_ARGS__)
#define compiled_u8_result(...) STACK_CALL(u8_result,__VA_ARGS__)
#define compiled_s16_result(...) STACK_CALL(s16_result,__VA_ARGS__)
#define compiled_u16_result(...) STACK_CALL(u16_result,__VA_ARGS__)
#define compiled_bool_result(...) STACK_CALL(bool_result,__VA_ARGS__)

#define compiled_va_stack(...) STACK_CALL(va_stack,__VA_ARGS__)
#define compiled_va_narrow(...) STACK_CALL(va_narrow,__VA_ARGS__)
#define compiled_va_narrow_stack(...) STACK_CALL(va_narrow_stack,__VA_ARGS__)
#endif
#ifdef P_STACK_LINK
#define P_STACK_SECTION "socket"
#else
#define P_STACK_SECTION "syscall"
#endif
static __always_inline word fixture_input(struct fixture_context *state)
{
#ifdef P_STACK_LINK
 return 0;
#else
 return state->input;
#endif
}
static __always_inline int fixture_result(struct fixture_context *state,word value)
{
#ifdef P_STACK_LINK
 return value;
#else
 state->result=value;
 return 0;
#endif
}
SEC(P_STACK_SECTION) int scalar7(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 return fixture_result(state,compiled7(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
SEC(P_STACK_SECTION) int scalar10(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 return fixture_result(state,compiled10(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9));
}
SEC(P_STACK_SECTION) int byval24(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 struct abi_wide value={x,x+1,x+2};
 return fixture_result(state,compiled_byval(value,x+3));
}
SEC(P_STACK_SECTION) int byval_rollback(void *ctx)
{
 struct fixture_context *state=ctx;
 word x=fixture_input(state);
 struct abi_pair value={x+5,x+6};
 return fixture_result(state,compiled_rollback(x,x+1,x+2,x+3,x+4,value,x+7));
}
SEC(P_STACK_SECTION) int result24(void *ctx)
{
 struct fixture_context *state=ctx;
 struct abi_wide value=compiled_sret(fixture_input(state));
 return fixture_result(state,value.a*19+value.b*23+value.c*29);
}
SEC(P_STACK_SECTION) int pairarg16(void *ctx)
{
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_pair value={x,x+1};
 return fixture_result(state,compiled_pairarg(value,x+2));
}
SEC(P_STACK_SECTION) int result9(void *ctx)
{
 struct fixture_context *state=ctx;
 struct abi_packed value=compiled_packed(fixture_input(state));
 return fixture_result(state,value.tag*19+value.value*23);
}
SEC(P_STACK_SECTION) int result16(void *ctx)
{
 struct fixture_context *state=ctx;
 struct abi_pair value=compiled_pair(fixture_input(state));
 return fixture_result(state,value.lo*19+value.hi*23);
}
SEC(P_STACK_SECTION) int result_void(void *ctx)
{
 struct fixture_context *state=ctx;word value=0;
 compiled_void(&value,fixture_input(state));
 return fixture_result(state,value);
}
SEC(P_STACK_SECTION) int alignment(void *ctx)
{
 struct fixture_context *state=ctx;
 return fixture_result(state,compiled_alignment(fixture_input(state)));
}
SEC(P_STACK_SECTION) int result_pointer(void *ctx)
{
 struct fixture_context *state=ctx;const char *p=compiled_pointer(fixture_input(state));
 if(!p)return 1;
 return fixture_result(state,(unsigned char)*p);
}
SEC(P_STACK_SECTION) int variadic_unused(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_va_unused(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
#ifdef P_STACK_INDIRECT
/* Volatile source storage keeps a real function-address load and callx. */
SEC(P_STACK_SECTION) int variadic_unused_symbol(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 __typeof__(&compiled_va_unused) volatile target=&compiled_va_unused;
 return fixture_result(state,target(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
SEC(P_STACK_SECTION) int variadic_live_symbol(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 __typeof__(&compiled_va_gp) volatile target=&compiled_va_gp;
 return fixture_result(state,target(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
SEC(P_STACK_SECTION) int variadic_mixed_symbol(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 __typeof__(&compiled_va_unused) volatile target=x&1?&compiled_va_unused:&compiled_va_gp;
 return fixture_result(state,target(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
#endif
SEC(P_STACK_SECTION) int variadic_narrow(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_va_narrow(x,(int)(x^0x80000000UL),(unsigned)(x+0x80000001UL),x+3,-(int)x-4,(unsigned)(x+0x80000005UL),(int)(x+6)));
}
SEC(P_STACK_SECTION) int variadic_narrow_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_va_narrow_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,(int)(x^0x80000000UL),(unsigned)(x+0x80000009UL),x+10));
}
SEC(P_STACK_SECTION) int named32(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_named32((int)(x^0x80000000UL),(unsigned)(x+0x80000001UL),-(int)x-2,(unsigned)(x+3),(int)(x+4),(unsigned)(x+5),-(int)x-6,(unsigned)(x+0x80000007UL)));
}
SEC(P_STACK_SECTION) int named32_forward(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_named32_forward((int)(x^0x80000000UL)));
}
SEC(P_STACK_SECTION) int s8_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,(word)(long)compiled_s8_result((int)x));
}
SEC(P_STACK_SECTION) int u8_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,(word)(long)compiled_u8_result((int)x));
}
SEC(P_STACK_SECTION) int s16_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,(word)(long)compiled_s16_result((int)x));
}
SEC(P_STACK_SECTION) int u16_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,(word)(long)compiled_u16_result((int)x));
}
SEC(P_STACK_SECTION) int bool_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,(word)(long)compiled_bool_result((int)x));
}
SEC(P_STACK_SECTION) int fields32(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_fields value={.a=x,.b=x>>3,.c=x>>8,.d=x>>17},result=compiled_fields(value);
 return fixture_result(state,(word)result.a*3+(word)result.b*5+(word)result.c*7+(word)result.d*11);
}
SEC(P_STACK_SECTION) int fields128(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_wide_fields value={.a=x,.b=x>>37,.c=x+1,.d=(x+1)>>41},result=compiled_wide_fields(value);
 return fixture_result(state,(word)result.a*19+(word)result.b*23+(word)result.c*29+(word)result.d*31);
}
SEC(P_STACK_SECTION) int fields32_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_fields value={.a=x,.b=x>>3,.c=x>>8,.d=x>>17},result=compiled_fields_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value);
 return fixture_result(state,(word)result.a*3+(word)result.b*5+(word)result.c*7+(word)result.d*11);
}
SEC(P_STACK_SECTION) int fields128_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_wide_fields value={.a=x,.b=x>>37,.c=x+1,.d=(x+1)>>41},result=compiled_wide_fields_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value);
 return fixture_result(state,(word)result.a*19+(word)result.b*23+(word)result.c*29+(word)result.d*31);
}
SEC(P_STACK_SECTION) int union8(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 union abi_union8 value={.bits=x},result=compiled_union8(value);
 return fixture_result(state,result.bits);
}
SEC(P_STACK_SECTION) int union16(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 union abi_union16 value={.pair={x,x+1}},result=compiled_union16(value);
 return fixture_result(state,result.pair.lo*19+result.pair.hi*23);
}
SEC(P_STACK_SECTION) int union8_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 union abi_union8 value={.bits=x},result=compiled_union8_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value);
 return fixture_result(state,result.bits);
}
SEC(P_STACK_SECTION) int union16_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 union abi_union16 value={.pair={x,x+1}},result=compiled_union16_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value);
 return fixture_result(state,result.pair.lo*19+result.pair.hi*23);
}
SEC(P_STACK_SECTION) int noclass_gap(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_gap value;
 __builtin_memset(&value,0x5a,sizeof(value));value.value=x;
 return fixture_result(state,compiled_gap(value));
}
SEC(P_STACK_SECTION) int noclass_tail(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_tail value;
 __builtin_memset(&value,0x5a,sizeof(value));value.value=x;
 return fixture_result(state,compiled_tail(value));
}
SEC(P_STACK_SECTION) int noclass_gap_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_gap value;
 __builtin_memset(&value,0x5a,sizeof(value));value.value=x;
 return fixture_result(state,compiled_gap_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value));
}
SEC(P_STACK_SECTION) int noclass_tail_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_tail value;
 __builtin_memset(&value,0x5a,sizeof(value));value.value=x;
 return fixture_result(state,compiled_tail_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value));
}
SEC(P_STACK_SECTION) int record_arg3(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_record3 value={};for(unsigned i=0;i<3;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
 return fixture_result(state,compiled_record_arg3(value));
}
SEC(P_STACK_SECTION) int record_arg4(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_record4 value={};for(unsigned i=0;i<4;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
 return fixture_result(state,compiled_record_arg4(value));
}
SEC(P_STACK_SECTION) int record_arg11(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_record11 value={};for(unsigned i=0;i<11;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
 return fixture_result(state,compiled_record_arg11(x,x+1,x+2,x+3,x+4,x+5,x+6,value));
}
SEC(P_STACK_SECTION) int record_arg12(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_record12 value={};for(unsigned i=0;i<12;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
 return fixture_result(state,compiled_record_arg12(x,x+1,x+2,x+3,x+4,x+5,x+6,value));
}
SEC(P_STACK_SECTION) int record3(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state),sum=0;
 struct abi_record3 value=compiled_record3(x);
 for(unsigned i=0;i<3;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return fixture_result(state,sum);
}
SEC(P_STACK_SECTION) int record4(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state),sum=0;
 struct abi_record4 value=compiled_record4(x);
 for(unsigned i=0;i<4;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return fixture_result(state,sum);
}
SEC(P_STACK_SECTION) int record11(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state),sum=0;
 struct abi_record11 value=compiled_record11(x);
 for(unsigned i=0;i<11;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return fixture_result(state,sum);
}
SEC(P_STACK_SECTION) int record12(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state),sum=0;
 struct abi_record12 value=compiled_record12(x);
 for(unsigned i=0;i<12;i++)sum+=(word)value.bytes[i]*(i*2+3);
 return fixture_result(state,sum);
}
SEC(P_STACK_SECTION) int int_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,(word)(long)compiled_int_result((int)(x^0x80000000UL)));
}
SEC(P_STACK_SECTION) int subword(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_subword((signed char)(x+0x80),(unsigned char)(x+0x81),(short)(x+0x8002),(unsigned short)(x+0x8003),(_Bool)(x&1),(unsigned char)(x+5),(signed char)(x+0x86),(unsigned short)(x+0x8007)));
}
SEC(P_STACK_SECTION) int variadic_gp(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_va_gp(x,x+1,x+2,x+3,x+4,x+5,x+6));
}
SEC(P_STACK_SECTION) int variadic_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_va_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9,x+10));
}
SEC(P_STACK_SECTION) int symbol_call(void *ctx) {
 struct fixture_context *state=ctx;return fixture_result(state,compiled_symbol_call(fixture_input(state)));
}
SEC(P_STACK_SECTION) int symbol_choice(void *ctx) {
 struct fixture_context *state=ctx;return fixture_result(state,compiled_symbol_choice(fixture_input(state)));
}
SEC(P_STACK_SECTION) int packed_input(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_packed value={(unsigned char)x,x+1};
 return fixture_result(state,compiled_packed_input(value,x+2));
}
SEC(P_STACK_SECTION) int packed_input_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_packed value={(unsigned char)x,x+1};
 return fixture_result(state,compiled_packed_input_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value,x+7));
}
SEC(P_STACK_SECTION) int empty_union_argument(void *ctx) {
 struct fixture_context *state=ctx;
 return fixture_result(state,compiled_empty_union_argument((union abi_empty_union){},fixture_input(state)));
}
SEC(P_STACK_SECTION) int empty_union_result(void *ctx) {
 struct fixture_context *state=ctx;word value=0;
 compiled_empty_union_result(&value,fixture_input(state));return fixture_result(state,value);
}
SEC(P_STACK_SECTION) int empty_union_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 return fixture_result(state,compiled_empty_union_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,(union abi_empty_union){},x+7));
}
SEC(P_STACK_SECTION) int empty_argument(void *ctx) {
 struct fixture_context *state=ctx;
 return fixture_result(state,compiled_empty_argument((struct abi_empty){},fixture_input(state)));
}
SEC(P_STACK_SECTION) int empty_result(void *ctx) {
 struct fixture_context *state=ctx;word value=0;
 compiled_empty_result(&value,fixture_input(state));
 return fixture_result(state,value);
}
SEC(P_STACK_SECTION) int int128_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 abi_u128 a=((abi_u128)(x+1)<<64)|x,b=((abi_u128)(x+3)<<64)|(x+2);
 abi_u128 value=compiled_int128(a,b);
 return fixture_result(state,(word)value*19+(word)(value>>64)*23);
}
SEC(P_STACK_SECTION) int pair_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_pair v={x+7,x+8};
 return fixture_result(state,compiled_pair_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,v));
}
SEC(P_STACK_SECTION) int int128_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);abi_u128 v=((abi_u128)(x+8)<<64)|(x+7);
 return fixture_result(state,compiled_int128_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,v));
}
SEC(P_STACK_SECTION) int aligned_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);struct abi_aligned_pair v={x+7,x+8};
 return fixture_result(state,compiled_aligned_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,v));
}
SEC(P_STACK_SECTION) int int128_rollback(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);abi_u128 v=((abi_u128)(x+6)<<64)|(x+5);
 return fixture_result(state,compiled_int128_rollback(x,x+1,x+2,x+3,x+4,v,x+7));
}
char _license[] SEC("license")="GPL";

SEC(P_STACK_SECTION) int variadic_byval(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_wide value={x,x+1,x+2};
 return fixture_result(state,compiled_va_byval(value,x+3,x+4,x+5,x+6,x+7,x+8,x+9));
}
SEC(P_STACK_SECTION) int variadic_result(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_wide value=compiled_va_result(x,x+1,x+2,x+3,x+4,x+5,x+6);
 return fixture_result(state,value.a*23+value.b*29+value.c*31);
}

SEC(P_STACK_SECTION) int ptr_fields(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state),data=x+21;
 struct abi_ptr_fields value={.data=&data,.a=x,.b=x>>37};
 return fixture_result(state,compiled_ptr_fields(value,x+2));
}
SEC(P_STACK_SECTION) int ptr_fields_stack(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state),data=x+21;
 struct abi_ptr_fields value={.data=&data,.a=x,.b=x>>37};
 return fixture_result(state,compiled_ptr_fields_stack(x,x+1,x+2,x+3,x+4,x+5,x+6,value,x+7));
}
#ifdef P_STACK_INDIRECT
SEC(P_STACK_SECTION) int ptr_fields_scalar(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_ptr_fields value={.data=(const word *)x,.a=x,.b=x>>37};
 return fixture_result(state,compiled_ptr_fields(value,x+2));
}
SEC(P_STACK_SECTION) int ptr_fields_null(void *ctx) {
 struct fixture_context *state=ctx;word x=fixture_input(state);
 struct abi_ptr_fields value={.data=0,.a=x,.b=x>>37};
 return fixture_result(state,compiled_ptr_fields(value,x+2));
}
#endif
