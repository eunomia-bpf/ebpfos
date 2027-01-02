/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_NATIVE_STACK_TYPES_H
#define P_NATIVE_STACK_TYPES_H
#include "types.h"
typedef unsigned __int128 abi_u128;
struct abi_empty {};
union abi_empty_union {};
struct abi_record3 {unsigned char bytes[3];};
struct abi_record4 {unsigned char bytes[4];};
struct abi_record11 {unsigned char bytes[11];};
struct abi_record12 {unsigned char bytes[12];};

struct abi_fields {unsigned a:3,b:5,c:9,d:15;};
struct abi_wide_fields {unsigned long a:37,b:27,c:41,d:23;};
struct abi_ptr_fields {const word __attribute__((btf_type_tag("nonnull"))) *data;unsigned long a:37,b:27;};
union abi_union8 {word bits;unsigned char bytes[8];};
union abi_union16 {struct abi_pair pair;unsigned char bytes[16];};
struct abi_gap {unsigned long :64;word value;};
struct abi_tail {word value;unsigned long :64;};
struct abi_aligned_pair {word lo,hi;} __attribute__((aligned(16)));
struct abi_wide { word a, b, c; };
struct __attribute__((packed)) abi_packed { unsigned char tag; word value; };
/* Result lies in the component context output region. */
struct fixture_context { word input; word reserved[21]; word result; };
struct stack_request { unsigned int fd, tier; word input, result, result2, result3; };
word compiled7(word,word,word,word,word,word,word);
word compiled10(word,word,word,word,word,word,word,word,word,word);
word compiled_byval(struct abi_wide,word);
word compiled_rollback(word,word,word,word,word,struct abi_pair,word);
struct abi_wide compiled_sret(word);
word compiled_pairarg(struct abi_pair,word);
struct abi_packed compiled_packed(word);
word native_stack_alignment(void);
word compiled_alignment(word);
const char *compiled_pointer(word);
struct abi_pair compiled_pair(word);
void compiled_void(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word);
word compiled_va_unused(word,...);
word compiled_va_gp(word,...);
word compiled_va_byval(struct abi_wide,word,...);
struct abi_wide compiled_va_result(word,...);
word compiled_named32(int,unsigned b __attribute__((btf_decl_tag("arg:max:4294967295"))),int,unsigned,int,unsigned,int,unsigned h __attribute__((btf_decl_tag("arg:max:4294967295"))));
int compiled_int_result(int);
struct abi_record3 compiled_record3(word);
struct abi_record4 compiled_record4(word);
struct abi_record11 compiled_record11(word);
struct abi_record12 compiled_record12(word);

word compiled_record_arg3(struct abi_record3);
word compiled_record_arg4(struct abi_record4);
word compiled_record_arg11(word,word,word,word,word,word,word,struct abi_record11);
word compiled_record_arg12(word,word,word,word,word,word,word,struct abi_record12);

word compiled_gap(struct abi_gap);
word compiled_tail(struct abi_tail);
word compiled_gap_stack(word,word,word,word,word,word,word,struct abi_gap);
word compiled_tail_stack(word,word,word,word,word,word,word,struct abi_tail);

union abi_union8 compiled_union8(union abi_union8);
union abi_union16 compiled_union16(union abi_union16);
union abi_union8 compiled_union8_stack(word,word,word,word,word,word,word,union abi_union8);
union abi_union16 compiled_union16_stack(word,word,word,word,word,word,word,union abi_union16);

struct abi_fields compiled_fields(struct abi_fields);
struct abi_wide_fields compiled_wide_fields(struct abi_wide_fields);
struct abi_fields compiled_fields_stack(word,word,word,word,word,word,word,struct abi_fields);
struct abi_wide_fields compiled_wide_fields_stack(word,word,word,word,word,word,word,struct abi_wide_fields);

signed char compiled_s8_result(int);
unsigned char compiled_u8_result(int);
short compiled_s16_result(int);
unsigned short compiled_u16_result(int);
_Bool compiled_bool_result(int);

word compiled_subword(signed char a,unsigned char b,short c,unsigned short d,_Bool e,unsigned char f,signed char g,unsigned short h);
word compiled_named32_forward(int x __attribute__((btf_decl_tag("arg:max:4294967295"))));
word compiled_va_narrow(word,...);
word compiled_va_narrow_stack(word,word,word,word,word,word,word,word,...);
word compiled_va_stack(word,word,word,word,word,word,word,word,...);
word compiled_symbol_call(word);
word compiled_symbol_choice(word);
word compiled_field_call(word);
word compiled_mixed_callx(word);
word compiled_ptr_fields(struct abi_ptr_fields,word);
word compiled_ptr_fields_stack(word,word,word,word,word,word,word,struct abi_ptr_fields,word);
word compiled_packed_input(struct abi_packed,word);
word compiled_packed_input_stack(word,word,word,word,word,word,word,struct abi_packed,word);
word compiled_empty_union_argument(union abi_empty_union,word);
union abi_empty_union compiled_empty_union_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word);
word compiled_empty_union_stack(word,word,word,word,word,word,word,union abi_empty_union,word);
word compiled_empty_argument(struct abi_empty,word);
struct abi_empty compiled_empty_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word);
abi_u128 compiled_int128(abi_u128,abi_u128);
word compiled_pair_stack(word,word,word,word,word,word,word,struct abi_pair);
word compiled_int128_stack(word,word,word,word,word,word,word,abi_u128);
word compiled_aligned_stack(word,word,word,word,word,word,word,struct abi_aligned_pair);
word compiled_int128_rollback(word,word,word,word,word,abi_u128,word);
struct stack_operations {
 __typeof__(compiled_ptr_fields) *ptr_fields;
 __typeof__(compiled_ptr_fields_stack) *ptr_fields_stack;
 __typeof__(compiled_va_byval) *va_byval;
 __typeof__(compiled_va_result) *va_result;
 __typeof__(compiled_packed_input) *packed_input;
 __typeof__(compiled_packed_input_stack) *packed_input_stack;

 __typeof__(compiled_symbol_call) *symbol_call;
 __typeof__(compiled_symbol_choice) *symbol_choice;
 word (*native_int)(int);
 __typeof__(compiled7) *seven;
 __typeof__(compiled10) *ten;
 __typeof__(compiled_byval) *byval;
 __typeof__(compiled_rollback) *rollback;
 __typeof__(compiled_sret) *sret;
 __typeof__(compiled_pairarg) *pairarg;
 __typeof__(compiled_packed) *packed;
 __typeof__(compiled_pair) *pair;
 __typeof__(compiled_void) *write;
 __typeof__(compiled_alignment) *alignment;
 __typeof__(compiled_pointer) *pointer;
 __typeof__(compiled_va_unused) *va_unused;
 __typeof__(compiled_va_gp) *va_gp;
 __typeof__(compiled_va_stack) *va_stack;
 __typeof__(compiled_va_narrow) *va_narrow;
 __typeof__(compiled_va_narrow_stack) *va_narrow_stack;
 __typeof__(compiled_empty_union_argument) *empty_union_argument;
 __typeof__(compiled_empty_union_result) *empty_union_result;
 __typeof__(compiled_empty_union_stack) *empty_union_stack;
 __typeof__(compiled_empty_argument) *empty_argument;
 __typeof__(compiled_empty_result) *empty_result;
 __typeof__(compiled_int128) *int128;
 __typeof__(compiled_pair_stack) *pair_stack;
 __typeof__(compiled_int128_stack) *int128_stack;
 __typeof__(compiled_aligned_stack) *aligned_stack;
 __typeof__(compiled_int128_rollback) *int128_rollback;
 __typeof__(compiled_named32) *named32;
 __typeof__(compiled_named32_forward) *named32_forward;
 __typeof__(compiled_subword) *subword;
 __typeof__(compiled_int_result) *int_result;
 __typeof__(compiled_s8_result) *s8_result;
 __typeof__(compiled_u8_result) *u8_result;
 __typeof__(compiled_s16_result) *s16_result;
 __typeof__(compiled_u16_result) *u16_result;
 __typeof__(compiled_bool_result) *bool_result;
 __typeof__(compiled_record3) *record3;
 __typeof__(compiled_record4) *record4;
 __typeof__(compiled_record11) *record11;
 __typeof__(compiled_record12) *record12;

 __typeof__(compiled_record_arg3) *record_arg3;
 __typeof__(compiled_record_arg4) *record_arg4;
 __typeof__(compiled_record_arg11) *record_arg11;
 __typeof__(compiled_record_arg12) *record_arg12;

 __typeof__(compiled_gap) *noclass_gap;
 __typeof__(compiled_tail) *noclass_tail;
 __typeof__(compiled_gap_stack) *noclass_gap_stack;
 __typeof__(compiled_tail_stack) *noclass_tail_stack;

 __typeof__(compiled_union8) *union8;
 __typeof__(compiled_union16) *union16;
 __typeof__(compiled_union8_stack) *union8_stack;
 __typeof__(compiled_union16_stack) *union16_stack;

 __typeof__(compiled_fields) *fields32;
 __typeof__(compiled_wide_fields) *fields128;
 __typeof__(compiled_fields_stack) *fields32_stack;
 __typeof__(compiled_wide_fields_stack) *fields128_stack;

};
const struct stack_operations *stack_operations_get(void);
#define STACK_REQUEST_BASE 0x50530000U
#endif
