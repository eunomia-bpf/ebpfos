// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <linux/module.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/delay.h>
#include <linux/stdarg.h>
#include <linux/interrupt.h>
#include <asm/ptrace.h>
#include "stack_types.h"
/* Separate native bodies make an unchanged/fallback entry observable. */
noinline __used word compiled7(word a,word b,word c,word d,word e,word f,word g) { return 0; }
noinline __used word compiled10(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j) { return 0; }
noinline __used word compiled_byval(struct abi_wide value,word input) { return 0; }
noinline __used word compiled_rollback(word a,word b,word c,word d,word e,struct abi_pair value,word z) { return 0; }
noinline __used struct abi_wide compiled_sret(word input) { return (struct abi_wide){}; }
noinline __used word compiled_pairarg(struct abi_pair value,word input) { return 0; }
noinline __used struct abi_packed compiled_packed(word input) { return (struct abi_packed){}; }
noinline __used word native_stack_alignment(void) {return (word)__builtin_frame_address(0)&15;}
noinline __used word native_sleep_value(word x) {
 word wrong_context=!in_task()||irqs_disabled()||in_atomic();
 msleep(1);return x+wrong_context;
}
EXPORT_SYMBOL_GPL(native_sleep_value);
noinline __used long native_sleep_context_callback(const struct pt_regs *regs) {return 0;}
EXPORT_SYMBOL_GPL(native_sleep_context_callback);
noinline __used word compiled_alignment(word x) {return 0;}
noinline __used const char *compiled_pointer(word x) {return NULL;}
EXPORT_SYMBOL_GPL(compiled_pointer);
EXPORT_SYMBOL_GPL(native_stack_alignment);
EXPORT_SYMBOL_GPL(compiled_alignment);
noinline __used struct abi_pair compiled_pair(word x) {return (struct abi_pair){};}
noinline __used void compiled_void(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word x) {}
EXPORT_SYMBOL_GPL(compiled_pair);
EXPORT_SYMBOL_GPL(compiled_void);
EXPORT_SYMBOL_GPL(compiled_pairarg);
EXPORT_SYMBOL_GPL(compiled_packed);
EXPORT_SYMBOL_GPL(compiled7);
EXPORT_SYMBOL_GPL(compiled10);
EXPORT_SYMBOL_GPL(compiled_byval);
EXPORT_SYMBOL_GPL(compiled_rollback);
EXPORT_SYMBOL_GPL(compiled_sret);
noinline __used word compiled_va_unused(word x,...) {return 0;}
/* The original Native bodies consume their actual scalar tails. Volatile
 * private stores retain those reads while the observable baseline stays zero.
 */
noinline __used word compiled_va_narrow(word x,...) {
 va_list ap;va_start(ap,x);volatile int a=va_arg(ap,int);
 volatile unsigned b=va_arg(ap,unsigned);volatile word c=va_arg(ap,word);
 a=va_arg(ap,int);b=va_arg(ap,unsigned);a=va_arg(ap,int);
 va_end(ap);(void)a;(void)b;(void)c;return 0;
}
noinline __used word compiled_va_narrow_stack(word a,word b,word c,word d,word e,word f,word g,word h,...) {
 va_list ap;va_start(ap,h);volatile int i=va_arg(ap,int);
 volatile unsigned j=va_arg(ap,unsigned);volatile word k=va_arg(ap,word);
 va_end(ap);(void)i;(void)j;(void)k;return 0;
}
EXPORT_SYMBOL_GPL(compiled_va_narrow);
EXPORT_SYMBOL_GPL(compiled_va_narrow_stack);
noinline __used word native_packed_input(struct abi_packed value,word bias) {return (word)value.tag*3+value.value*5+bias*7;}
EXPORT_SYMBOL_GPL(native_packed_input);
noinline __used word compiled_ptr_fields(struct abi_ptr_fields value,word x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_ptr_fields);
noinline __used word compiled_ptr_fields_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_ptr_fields value,word x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_ptr_fields_stack);
noinline __used word compiled_packed_input(struct abi_packed value,word bias) {return 0;}
EXPORT_SYMBOL_GPL(compiled_packed_input);
noinline __used word compiled_packed_input_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_packed value,word last) {return 0;}
EXPORT_SYMBOL_GPL(compiled_packed_input_stack);
noinline __used word native_word32_echo(int x) {return (word)(long)x*3+7;}
EXPORT_SYMBOL_GPL(native_word32_echo);
/* Ordinary Native providers, without registered kfunc effect protocols. */
noinline __used word native_symbol_echo(int x) {volatile word value=(word)(long)x*3+7;return value;}
EXPORT_SYMBOL_GPL(native_symbol_echo);
noinline __used word native_symbol_other(int x) {return (word)(long)x*5+13;}
EXPORT_SYMBOL_GPL(native_symbol_other);
noinline __used word compiled_symbol_call(word x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_symbol_call);
noinline __used word compiled_symbol_choice(word x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_symbol_choice);
noinline __used word compiled_field_call(word x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_field_call);
noinline __used word compiled_mixed_callx(word x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_mixed_callx);

noinline __used word compiled_named32(int a,unsigned b __attribute__((btf_decl_tag("arg:max:4294967295"))),int c,unsigned d,int e,unsigned f,int g,unsigned h __attribute__((btf_decl_tag("arg:max:4294967295")))) {return 0;}
noinline __used word compiled_named32_forward(int x __attribute__((btf_decl_tag("arg:max:4294967295")))) {return 0;}
EXPORT_SYMBOL_GPL(compiled_named32);
EXPORT_SYMBOL_GPL(compiled_named32_forward);
noinline __used word compiled_subword(signed char a,unsigned char b,short c,unsigned short d,_Bool e,unsigned char f,signed char g,unsigned short h) {return 0;}
EXPORT_SYMBOL_GPL(compiled_subword);
/* The int output operand defines EAX; unrelated upper RAX bits are permitted
 * by the native C return ABI. This is an ordinary Native scalar consumer.
 */
noinline __used int native_int_result(int x) {
 int result;
 asm volatile("movabsq $0x1234567800000000, %%rax\n\tmovl %1, %%edx\n\torq %%rdx, %%rax"
  : "=a"(result) : "D"(x) : "rdx", "cc");
 return result;
}
EXPORT_SYMBOL_GPL(native_int_result);
noinline __used int compiled_int_result(int x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_int_result);
noinline __used struct abi_fields native_fields(struct abi_fields value) {value.a+=1;value.b^=0x15;value.c+=3;value.d^=0x1234;return value;}
EXPORT_SYMBOL_GPL(native_fields);
noinline __used struct abi_fields compiled_fields(struct abi_fields value) {return (struct abi_fields){};}
EXPORT_SYMBOL_GPL(compiled_fields);
noinline __used struct abi_wide_fields native_wide_fields(struct abi_wide_fields value) {value.a+=3;value.b^=0x55aa55;value.c+=7;value.d^=0x334455;return value;}
EXPORT_SYMBOL_GPL(native_wide_fields);
noinline __used struct abi_wide_fields compiled_wide_fields(struct abi_wide_fields value) {return (struct abi_wide_fields){};}
EXPORT_SYMBOL_GPL(compiled_wide_fields);
noinline __used struct abi_fields compiled_fields_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_fields value) {return (struct abi_fields){};}
EXPORT_SYMBOL_GPL(compiled_fields_stack);
noinline __used struct abi_wide_fields compiled_wide_fields_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_wide_fields value) {return (struct abi_wide_fields){};}
EXPORT_SYMBOL_GPL(compiled_wide_fields_stack);
noinline __used union abi_union8 native_union8(union abi_union8 value) {value.bits=value.bits*3+7;return value;}
EXPORT_SYMBOL_GPL(native_union8);
noinline __used union abi_union8 compiled_union8(union abi_union8 value) {return (union abi_union8){};}
EXPORT_SYMBOL_GPL(compiled_union8);
noinline __used union abi_union16 native_union16(union abi_union16 value) {value.pair.lo=value.pair.lo*3+7;value.pair.hi=value.pair.hi*5+11;return value;}
EXPORT_SYMBOL_GPL(native_union16);
noinline __used union abi_union16 compiled_union16(union abi_union16 value) {return (union abi_union16){};}
EXPORT_SYMBOL_GPL(compiled_union16);
noinline __used union abi_union8 compiled_union8_stack(word a,word b,word c,word d,word e,word f,word g,union abi_union8 value) {return (union abi_union8){};}
EXPORT_SYMBOL_GPL(compiled_union8_stack);
noinline __used union abi_union16 compiled_union16_stack(word a,word b,word c,word d,word e,word f,word g,union abi_union16 value) {return (union abi_union16){};}
EXPORT_SYMBOL_GPL(compiled_union16_stack);
noinline __used word native_gap(struct abi_gap value) {return value.value*5+7;}
EXPORT_SYMBOL_GPL(native_gap);
noinline __used word compiled_gap(struct abi_gap value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_gap);
noinline __used word native_tail(struct abi_tail value) {return value.value*5+7;}
EXPORT_SYMBOL_GPL(native_tail);
noinline __used word compiled_tail(struct abi_tail value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_tail);
noinline __used word compiled_gap_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_gap value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_gap_stack);
noinline __used word compiled_tail_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_tail value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_tail_stack);
noinline __used word native_record_consume3(struct abi_record3 value) {
 word sum=0;for(unsigned i=0;i<3;i++)sum+=(word)value.bytes[i]*(i*2+3);return sum;
}
EXPORT_SYMBOL_GPL(native_record_consume3);
noinline __used word compiled_record_arg3(struct abi_record3 value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_record_arg3);
noinline __used word native_record_consume4(struct abi_record4 value) {
 word sum=0;for(unsigned i=0;i<4;i++)sum+=(word)value.bytes[i]*(i*2+3);return sum;
}
EXPORT_SYMBOL_GPL(native_record_consume4);
noinline __used word compiled_record_arg4(struct abi_record4 value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_record_arg4);
noinline __used word native_record_consume11(struct abi_record11 value) {
 word sum=0;for(unsigned i=0;i<11;i++)sum+=(word)value.bytes[i]*(i*2+3);return sum;
}
EXPORT_SYMBOL_GPL(native_record_consume11);
noinline __used word compiled_record_arg11(word a,word b,word c,word d,word e,word f,word g,struct abi_record11 value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_record_arg11);
noinline __used word native_record_consume12(struct abi_record12 value) {
 word sum=0;for(unsigned i=0;i<12;i++)sum+=(word)value.bytes[i]*(i*2+3);return sum;
}
EXPORT_SYMBOL_GPL(native_record_consume12);
noinline __used word compiled_record_arg12(word a,word b,word c,word d,word e,word f,word g,struct abi_record12 value) {return 0;}
EXPORT_SYMBOL_GPL(compiled_record_arg12);
noinline __used struct abi_record3 native_record3(word x) {(void)x;asm volatile("movabsq $0x123456789a000000, %rax\n\tmovl %edi, %ecx\n\tandl $0xffffff, %ecx\n\torq %rcx, %rax\n\tret");__builtin_unreachable();}
EXPORT_SYMBOL_GPL(native_record3);
noinline __used struct abi_record3 compiled_record3(word x) {return (struct abi_record3){};}
EXPORT_SYMBOL_GPL(compiled_record3);
noinline __used struct abi_record4 native_record4(word x) {(void)x;asm volatile("movabsq $0x1234567800000000, %rax\n\tmovl %edi, %ecx\n\torq %rcx, %rax\n\tret");__builtin_unreachable();}
EXPORT_SYMBOL_GPL(native_record4);
noinline __used struct abi_record4 compiled_record4(word x) {return (struct abi_record4){};}
EXPORT_SYMBOL_GPL(compiled_record4);
noinline __used struct abi_record11 native_record11(word x) {(void)x;asm volatile("movq %rdi, %rax\n\tmovabsq $0x123456789a000000, %rdx\n\tleal 1(%rdi), %ecx\n\tandl $0xffffff, %ecx\n\torq %rcx, %rdx\n\tret");__builtin_unreachable();}
EXPORT_SYMBOL_GPL(native_record11);
noinline __used struct abi_record11 compiled_record11(word x) {return (struct abi_record11){};}
EXPORT_SYMBOL_GPL(compiled_record11);
noinline __used struct abi_record12 native_record12(word x) {(void)x;asm volatile("movq %rdi, %rax\n\tmovabsq $0x1234567800000000, %rdx\n\tleal 1(%rdi), %ecx\n\torq %rcx, %rdx\n\tret");__builtin_unreachable();}
EXPORT_SYMBOL_GPL(native_record12);
noinline __used struct abi_record12 compiled_record12(word x) {return (struct abi_record12){};}
EXPORT_SYMBOL_GPL(compiled_record12);

noinline __used signed char native_s8_result(int x) {
 signed char value;
 asm volatile("movabsq $0x123456789abcde00, %%rax\n\tmovb %b1, %b0" : "=a"(value) : "D"(x) : "rdx", "cc");
 return value;
}
EXPORT_SYMBOL_GPL(native_s8_result);
noinline __used signed char compiled_s8_result(int x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_s8_result);
noinline __used unsigned char native_u8_result(int x) {
 unsigned char value;
 asm volatile("movabsq $0x123456789abcde00, %%rax\n\tmovb %b1, %b0" : "=a"(value) : "D"(x) : "rdx", "cc");
 return value;
}
EXPORT_SYMBOL_GPL(native_u8_result);
noinline __used unsigned char compiled_u8_result(int x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_u8_result);
noinline __used short native_s16_result(int x) {
 short value;
 asm volatile("movabsq $0x123456789abc0000, %%rax\n\tmovw %w1, %w0" : "=a"(value) : "D"(x) : "rdx", "cc");
 return value;
}
EXPORT_SYMBOL_GPL(native_s16_result);
noinline __used short compiled_s16_result(int x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_s16_result);
noinline __used unsigned short native_u16_result(int x) {
 unsigned short value;
 asm volatile("movabsq $0x123456789abc0000, %%rax\n\tmovw %w1, %w0" : "=a"(value) : "D"(x) : "rdx", "cc");
 return value;
}
EXPORT_SYMBOL_GPL(native_u16_result);
noinline __used unsigned short compiled_u16_result(int x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_u16_result);
noinline __used _Bool native_bool_result(int x) {
 _Bool value;
 asm volatile("movabsq $0x123456789abcde00, %%rax\n\tmovl %1, %%edx\n\tandl $1, %%edx\n\torb %%dl, %b0" : "=a"(value) : "D"(x) : "rdx", "cc");
 return value;
}
EXPORT_SYMBOL_GPL(native_bool_result);
noinline __used _Bool compiled_bool_result(int x) {return 0;}
EXPORT_SYMBOL_GPL(compiled_bool_result);

noinline __used word compiled_va_byval(struct abi_wide value,word x,...) {
 va_list ap;va_start(ap,x);volatile word seen=va_arg(ap,word);
 seen=va_arg(ap,word);seen=va_arg(ap,word);seen=va_arg(ap,word);
 seen=va_arg(ap,word);seen=va_arg(ap,word);va_end(ap);(void)seen;return 0;
}
noinline __used struct abi_wide compiled_va_result(word x,...) {
 va_list ap;va_start(ap,x);volatile word seen=va_arg(ap,word);
 seen=va_arg(ap,word);seen=va_arg(ap,word);seen=va_arg(ap,word);
 seen=va_arg(ap,word);seen=va_arg(ap,word);va_end(ap);(void)seen;
 return (struct abi_wide){};
}
EXPORT_SYMBOL_GPL(compiled_va_byval);
EXPORT_SYMBOL_GPL(compiled_va_result);
noinline __used word compiled_va_gp(word x,...) {
 va_list ap;va_start(ap,x);
 volatile word seen=va_arg(ap,word);seen=va_arg(ap,word);seen=va_arg(ap,word);
 seen=va_arg(ap,word);seen=va_arg(ap,word);seen=va_arg(ap,word);
 va_end(ap);(void)seen;return 0;
}
noinline __used word compiled_va_stack(word a,word b,word c,word d,word e,word f,word g,word h,...) {
 va_list ap;va_start(ap,h);
 volatile word seen=va_arg(ap,word);seen=va_arg(ap,word);seen=va_arg(ap,word);
 va_end(ap);(void)seen;return 0;
}
EXPORT_SYMBOL_GPL(compiled_va_unused);
EXPORT_SYMBOL_GPL(compiled_va_gp);
EXPORT_SYMBOL_GPL(compiled_va_stack);
noinline __used word compiled_empty_union_argument(union abi_empty_union empty,word x) {return 0;}
noinline __used union abi_empty_union compiled_empty_union_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word x) {return (union abi_empty_union){};}
noinline __used word compiled_empty_union_stack(word a,word b,word c,word d,word e,word f,word g,union abi_empty_union empty,word last) {return 0;}
EXPORT_SYMBOL_GPL(compiled_empty_union_argument);
EXPORT_SYMBOL_GPL(compiled_empty_union_result);
EXPORT_SYMBOL_GPL(compiled_empty_union_stack);
noinline __used word compiled_empty_argument(struct abi_empty empty,word x) {return 0;}
noinline __used struct abi_empty compiled_empty_result(word *out __attribute__((btf_decl_tag("arg:nonnull"))),word x) {return (struct abi_empty){};}
EXPORT_SYMBOL_GPL(compiled_empty_argument);
EXPORT_SYMBOL_GPL(compiled_empty_result);
noinline __used abi_u128 compiled_int128(abi_u128 a,abi_u128 b) {return 0;}
EXPORT_SYMBOL_GPL(compiled_int128);
noinline __used word compiled_pair_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_pair v) {return 0;}
noinline __used word compiled_int128_stack(word a,word b,word c,word d,word e,word f,word g,abi_u128 v) {return 0;}
noinline __used word compiled_aligned_stack(word a,word b,word c,word d,word e,word f,word g,struct abi_aligned_pair v) {return 0;}
EXPORT_SYMBOL_GPL(compiled_pair_stack);
EXPORT_SYMBOL_GPL(compiled_int128_stack);
EXPORT_SYMBOL_GPL(compiled_aligned_stack);
noinline __used word compiled_int128_rollback(word a,word b,word c,word d,word e,abi_u128 v,word z) {return 0;}
EXPORT_SYMBOL_GPL(compiled_int128_rollback);
static const struct stack_operations stack_operations={
 compiled_ptr_fields,compiled_ptr_fields_stack,
 compiled_va_byval,compiled_va_result,
 compiled_packed_input,compiled_packed_input_stack,
 compiled_symbol_call,compiled_symbol_choice,native_symbol_echo,
 compiled7,compiled10,compiled_byval,compiled_rollback,compiled_sret,
 compiled_pairarg,compiled_packed,compiled_pair,compiled_void,compiled_alignment,compiled_pointer,
 compiled_va_unused,compiled_va_gp,compiled_va_stack,compiled_va_narrow,compiled_va_narrow_stack,compiled_empty_union_argument,compiled_empty_union_result,compiled_empty_union_stack,compiled_empty_argument,compiled_empty_result,compiled_int128,compiled_pair_stack,compiled_int128_stack,compiled_aligned_stack,compiled_int128_rollback,compiled_named32,compiled_named32_forward,compiled_subword,compiled_int_result,compiled_s8_result,compiled_u8_result,compiled_s16_result,compiled_u16_result,compiled_bool_result,compiled_record3,compiled_record4,compiled_record11,compiled_record12,compiled_record_arg3,compiled_record_arg4,compiled_record_arg11,compiled_record_arg12,compiled_gap,compiled_tail,compiled_gap_stack,compiled_tail_stack,compiled_union8,compiled_union16,compiled_union8_stack,compiled_union16_stack,compiled_fields,compiled_wide_fields,compiled_fields_stack,compiled_wide_fields_stack
};
noinline __used const struct stack_operations *stack_operations_get(void) {return &stack_operations;}
EXPORT_SYMBOL_GPL(stack_operations_get);
static unsigned long volatile native_targets[] = {
 (unsigned long)compiled7,(unsigned long)compiled10,(unsigned long)compiled_byval,
 (unsigned long)compiled_rollback,(unsigned long)compiled_sret,
 (unsigned long)compiled_pairarg,(unsigned long)compiled_packed,
 (unsigned long)compiled_pair,(unsigned long)compiled_void,(unsigned long)compiled_alignment,(unsigned long)compiled_pointer,
 (unsigned long)compiled_va_unused,(unsigned long)compiled_va_gp,(unsigned long)compiled_va_stack,
 (unsigned long)compiled_empty_argument,(unsigned long)compiled_empty_result,(unsigned long)compiled_int128,
 (unsigned long)compiled_pair_stack,(unsigned long)compiled_int128_stack,(unsigned long)compiled_aligned_stack,(unsigned long)compiled_int128_rollback,
 (unsigned long)compiled_va_narrow,(unsigned long)compiled_va_narrow_stack,
 (unsigned long)compiled_named32,(unsigned long)compiled_named32_forward,(unsigned long)compiled_subword,(unsigned long)compiled_int_result,(unsigned long)compiled_s8_result,(unsigned long)compiled_u8_result,(unsigned long)compiled_s16_result,(unsigned long)compiled_u16_result,(unsigned long)compiled_bool_result,(unsigned long)compiled_record3,(unsigned long)compiled_record4,(unsigned long)compiled_record11,(unsigned long)compiled_record12,(unsigned long)compiled_record_arg3,(unsigned long)compiled_record_arg4,(unsigned long)compiled_record_arg11,(unsigned long)compiled_record_arg12,(unsigned long)compiled_gap,(unsigned long)compiled_tail,(unsigned long)compiled_gap_stack,(unsigned long)compiled_tail_stack,(unsigned long)compiled_union8,(unsigned long)compiled_union16,(unsigned long)compiled_union8_stack,(unsigned long)compiled_union16_stack,(unsigned long)compiled_fields,(unsigned long)compiled_wide_fields,(unsigned long)compiled_fields_stack,(unsigned long)compiled_wide_fields_stack,(unsigned long)compiled_empty_union_argument,(unsigned long)compiled_empty_union_result,(unsigned long)compiled_empty_union_stack,(unsigned long)compiled_symbol_call,(unsigned long)compiled_symbol_choice,(unsigned long)compiled_packed_input,(unsigned long)compiled_packed_input_stack,
 (unsigned long)compiled_va_byval,(unsigned long)compiled_va_result,
 (unsigned long)compiled_ptr_fields,(unsigned long)compiled_ptr_fields_stack
};
static long stack_ioctl(struct file *file, unsigned int command, unsigned long address)
{
 struct stack_request request;
 struct bpf_prog *program;
 unsigned long entry;
 word x;
 long error = -EINVAL;
 command -= STACK_REQUEST_BASE;
 bool native_target = command & 0x100U;
 command &= ~0x100U;
 if (command >= ARRAY_SIZE(native_targets) || copy_from_user(&request, (void __user *)address, sizeof(request))) return -EINVAL;
 program = bpf_prog_get_type(request.fd, native_target ? BPF_PROG_TYPE_TRACING : BPF_PROG_TYPE_SYSCALL);
 if (IS_ERR(program)) return PTR_ERR(program);
 unsigned int compiled = program->aux->func_cnt == 1 ? 0 : 1;
 if (!program->aux->func || (program->aux->func_cnt != 1 && program->aux->func_cnt != 2) ||
     !program->aux->func[compiled]->jited ||
     (!program->aux->trusted_kernel && !program->aux->func_info_aux[compiled].verified)) goto out;
 entry = native_target ? READ_ONCE(native_targets[command]) : (unsigned long)program->aux->func[compiled]->bpf_func;
 request.tier = program->aux->trusted_kernel ? 1 : 0;
 x = request.input;
 switch (command) {
 case 0: {
  word (*fn)(word,word,word,word,word,word,word) = (void *)entry;
  request.result = fn(x,x+1,x+2,x+3,x+4,x+5,x+6);
  break;
 }
 case 1: {
  word (*fn)(word,word,word,word,word,word,word,word,word,word) = (void *)entry;
  request.result = fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9);
  break;
 }
 case 2: {
  word (*fn)(struct abi_wide,word) = (void *)entry;
  struct abi_wide value = {x,x+1,x+2};
  request.result = fn(value,x+3);
  break;
 }
 case 3: {
  word (*fn)(word,word,word,word,word,struct abi_pair,word) = (void *)entry;
  struct abi_pair value = {x+5,x+6};
  request.result = fn(x,x+1,x+2,x+3,x+4,value,x+7);
  break;
 }
 case 4: {
  struct abi_wide (*fn)(word) = (void *)entry;
  struct abi_wide value = fn(x);
  request.result = value.a;request.result2 = value.b;request.result3 = value.c;
  break;
 }
 case 5: {
  word (*fn)(struct abi_pair,word) = (void *)entry;
  struct abi_pair value={x,x+1};
  request.result=fn(value,x+2);
  break;
 }
 case 6: {
  struct abi_packed (*fn)(word) = (void *)entry;
  struct abi_packed value=fn(x);
  request.result=value.tag;request.result2=value.value;
  break;
 }
 case 7: {
  struct abi_pair (*fn)(word)=(void *)entry;
  struct abi_pair value=fn(x);request.result=value.lo;request.result2=value.hi;
  break;
 }
 case 8: {
  void (*fn)(word *,word)=(void *)entry;word value=0;
  fn(&value,x);request.result=value;
  break;
 }
 case 9: {
  word (*fn)(word)=(void *)entry;request.result=fn(x);break;
 }
 case 10: {
  const char *(*fn)(word)=(void *)entry;const char *p=fn(x);
  request.result=p?(unsigned char)*p:0;break;
 }
 case 11: {
  word (*fn)(word,...)=(void *)entry;request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6);break;
 }
 case 12: {
  word (*fn)(word,...)=(void *)entry;request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6);break;
 }
 case 13: {
  word (*fn)(word,word,word,word,word,word,word,word,...)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,x+8,x+9,x+10);break;
 }
 case 14: {
  word (*fn)(struct abi_empty,word)=(void *)entry;request.result=fn((struct abi_empty){},x);break;
 }
 case 15: {
  struct abi_empty (*fn)(word *,word)=(void *)entry;word value=0;fn(&value,x);request.result=value;break;
 }
 case 16: {
  abi_u128 (*fn)(abi_u128,abi_u128)=(void *)entry;
  abi_u128 a=((abi_u128)(x+1)<<64)|x,b=((abi_u128)(x+3)<<64)|(x+2),value=fn(a,b);
  request.result=(word)value;request.result2=value>>64;break;
 }
 case 17: {
  word (*fn)(word,word,word,word,word,word,word,struct abi_pair)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,(struct abi_pair){x+7,x+8});break;
 }
 case 18: {
  word (*fn)(word,word,word,word,word,word,word,abi_u128)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,((abi_u128)(x+8)<<64)|(x+7));break;
 }
 case 19: {
  word (*fn)(word,word,word,word,word,word,word,struct abi_aligned_pair)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,(struct abi_aligned_pair){x+7,x+8});break;
 }
 case 21: {
  word (*fn)(word,...)=(void *)entry;request.result=fn(x,(int)(x^0x80000000UL),(unsigned)(x+0x80000001UL),x+3,-(int)x-4,(unsigned)(x+0x80000005UL),(int)(x+6));break;
 }
 case 22: {
  word (*fn)(word,word,word,word,word,word,word,word,...)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,x+7,(int)(x^0x80000000UL),(unsigned)(x+0x80000009UL),x+10);break;
 }
 case 23: {
  word (*fn)(int,unsigned,int,unsigned,int,unsigned,int,unsigned)=(void *)entry;
  request.result=fn((int)(x^0x80000000UL),(unsigned)(x+0x80000001UL),-(int)x-2,(unsigned)(x+3),(int)(x+4),(unsigned)(x+5),-(int)x-6,(unsigned)(x+0x80000007UL));break;
 }
 case 27: {
  signed char (*fn)(int)=(void *)entry;request.result=(word)(long)fn((int)x);
  word argument=(unsigned)x,raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(native_s8_result) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=raw>>8;break;
 }
 case 28: {
  unsigned char (*fn)(int)=(void *)entry;request.result=(word)(long)fn((int)x);
  word argument=(unsigned)x,raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(native_u8_result) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=raw>>8;break;
 }
 case 29: {
  short (*fn)(int)=(void *)entry;request.result=(word)(long)fn((int)x);
  word argument=(unsigned)x,raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(native_s16_result) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=raw>>16;break;
 }
 case 30: {
  unsigned short (*fn)(int)=(void *)entry;request.result=(word)(long)fn((int)x);
  word argument=(unsigned)x,raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(native_u16_result) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=raw>>16;break;
 }
 case 31: {
  _Bool (*fn)(int)=(void *)entry;request.result=(word)(long)fn((int)x);
  word argument=(unsigned)x,raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(native_bool_result) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=raw>>8;break;
 }
 case 61: {
  word data=x+21;struct abi_ptr_fields value={.data=&data,.a=x,.b=x>>37};
  word (*fn)(struct abi_ptr_fields,word)=(void *)entry;request.result=fn(value,x+2);break;
 }
 case 62: {
  word data=x+21;struct abi_ptr_fields value={.data=&data,.a=x,.b=x>>37};
  word (*fn)(word,word,word,word,word,word,word,struct abi_ptr_fields,word)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value,x+7);break;
 }
 case 59: {
  word (*fn)(struct abi_wide,word,...)=(void *)entry;
  request.result=fn((struct abi_wide){x,x+1,x+2},x+3,x+4,x+5,x+6,x+7,x+8,x+9);break;
 }
 case 60: {
  struct abi_wide (*fn)(word,...)=(void *)entry;
  struct abi_wide value=fn(x,x+1,x+2,x+3,x+4,x+5,x+6);
  request.result=value.a*23+value.b*29+value.c*31;break;
 }
 case 57: {
  struct abi_packed value={(unsigned char)x,x+1};
  word (*fn)(struct abi_packed,word)=(void *)entry;request.result=fn(value,x+2);break;
 }
 case 58: {
  struct abi_packed value={(unsigned char)x,x+1};
  word (*fn)(word,word,word,word,word,word,word,struct abi_packed,word)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value,x+7);break;
 }
 case 55: case 56: {
  word (*fn)(word)=(void *)entry;request.result=fn(x);break;
 }
 case 52: {
  word (*fn)(union abi_empty_union,word)=(void *)entry;
  request.result=fn((union abi_empty_union){},x);break;
 }
 case 53: {
  union abi_empty_union (*fn)(word *,word)=(void *)entry;word value=0;
  fn(&value,x);request.result=value;break;
 }
 case 54: {
  word (*fn)(word,word,word,word,word,word,word,union abi_empty_union,word)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,(union abi_empty_union){},x+7);break;
 }
 case 48: {
  struct abi_fields value={.a=x,.b=x>>3,.c=x>>8,.d=x>>17};
  struct abi_fields (*fn)(struct abi_fields)=(void *)entry;
  struct abi_fields result=fn(value);request.result=(word)result.a*3+(word)result.b*5+(word)result.c*7+(word)result.d*11;break;
 }
 case 49: {
  struct abi_wide_fields value={.a=x,.b=x>>37,.c=x+1,.d=(x+1)>>41};
  struct abi_wide_fields (*fn)(struct abi_wide_fields)=(void *)entry;
  struct abi_wide_fields result=fn(value);request.result=(word)result.a*19+(word)result.b*23+(word)result.c*29+(word)result.d*31;break;
 }
 case 50: {
  struct abi_fields value={.a=x,.b=x>>3,.c=x>>8,.d=x>>17};
  struct abi_fields (*fn)(word,word,word,word,word,word,word,struct abi_fields)=(void *)entry;
  struct abi_fields result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);request.result=(word)result.a*3+(word)result.b*5+(word)result.c*7+(word)result.d*11;break;
 }
 case 51: {
  struct abi_wide_fields value={.a=x,.b=x>>37,.c=x+1,.d=(x+1)>>41};
  struct abi_wide_fields (*fn)(word,word,word,word,word,word,word,struct abi_wide_fields)=(void *)entry;
  struct abi_wide_fields result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);request.result=(word)result.a*19+(word)result.b*23+(word)result.c*29+(word)result.d*31;break;
 }
 case 44: {
  union abi_union8 value={.bits=x};
  union abi_union8 (*fn)(union abi_union8)=(void *)entry;
  union abi_union8 result=fn(value);request.result=result.bits;break;
 }
 case 45: {
  union abi_union16 value={.pair={x,x+1}};
  union abi_union16 (*fn)(union abi_union16)=(void *)entry;
  union abi_union16 result=fn(value);request.result=result.pair.lo;request.result2=result.pair.hi;break;
 }
 case 46: {
  union abi_union8 value={.bits=x};
  union abi_union8 (*fn)(word,word,word,word,word,word,word,union abi_union8)=(void *)entry;
  union abi_union8 result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);request.result=result.bits;break;
 }
 case 47: {
  union abi_union16 value={.pair={x,x+1}};
  union abi_union16 (*fn)(word,word,word,word,word,word,word,union abi_union16)=(void *)entry;
  union abi_union16 result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);request.result=result.pair.lo;request.result2=result.pair.hi;break;
 }
 case 40: {
  struct abi_gap value;memset(&value,0x5a,sizeof(value));value.value=x;
  word (*fn)(struct abi_gap)=(void *)entry;request.result=fn(value);break;
 }
 case 41: {
  struct abi_tail value;memset(&value,0x5a,sizeof(value));value.value=x;
  word (*fn)(struct abi_tail)=(void *)entry;request.result=fn(value);break;
 }
 case 42: {
  struct abi_gap value;memset(&value,0x5a,sizeof(value));value.value=x;
  word (*fn)(word,word,word,word,word,word,word,struct abi_gap)=(void *)entry;request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);break;
 }
 case 43: {
  struct abi_tail value;memset(&value,0x5a,sizeof(value));value.value=x;
  word (*fn)(word,word,word,word,word,word,word,struct abi_tail)=(void *)entry;request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);break;
 }
 case 36: {
  struct abi_record3 value={};for(unsigned i=0;i<3;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
  word argument=0xdeadbeefab000000UL|(x&0xffffffUL),raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(entry) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result=raw;break;
 }
 case 37: {
  struct abi_record4 value={};for(unsigned i=0;i<4;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
  word argument=0xdeadbeef00000000UL|(x&0xffffffffUL),raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(entry) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result=raw;break;
 }
 case 38: {
  struct abi_record11 value={};for(unsigned i=0;i<11;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
  word (*fn)(word,word,word,word,word,word,word,struct abi_record11)=(void *)entry;request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);break;
 }
 case 39: {
  struct abi_record12 value={};for(unsigned i=0;i<12;i++)value.bytes[i]=(unsigned char)((i<8?x:x+1)>>((i%8)*8));
  word (*fn)(word,word,word,word,word,word,word,struct abi_record12)=(void *)entry;request.result=fn(x,x+1,x+2,x+3,x+4,x+5,x+6,value);break;
 }
 case 32: {
  struct abi_record3 (*fn)(word)=(void *)entry;struct abi_record3 value=fn(x);
  request.result=0;for(unsigned i=0;i<3;i++)request.result+=(word)value.bytes[i]*(i*2+3);
  word arg=x,first,second;
  asm volatile("call *%[target]" : "=a"(first),"=d"(second),"+D"(arg)
   : [target] "r"(native_record3) : "rcx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=first>>24;break;
 }
 case 33: {
  struct abi_record4 (*fn)(word)=(void *)entry;struct abi_record4 value=fn(x);
  request.result=0;for(unsigned i=0;i<4;i++)request.result+=(word)value.bytes[i]*(i*2+3);
  word arg=x,first,second;
  asm volatile("call *%[target]" : "=a"(first),"=d"(second),"+D"(arg)
   : [target] "r"(native_record4) : "rcx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=first>>32;break;
 }
 case 34: {
  struct abi_record11 (*fn)(word)=(void *)entry;struct abi_record11 value=fn(x);
  request.result=0;for(unsigned i=0;i<11;i++)request.result+=(word)value.bytes[i]*(i*2+3);
  word arg=x,first,second;
  asm volatile("call *%[target]" : "=a"(first),"=d"(second),"+D"(arg)
   : [target] "r"(native_record11) : "rcx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=second>>24;break;
 }
 case 35: {
  struct abi_record12 (*fn)(word)=(void *)entry;struct abi_record12 value=fn(x);
  request.result=0;for(unsigned i=0;i<12;i++)request.result+=(word)value.bytes[i]*(i*2+3);
  word arg=x,first,second;
  asm volatile("call *%[target]" : "=a"(first),"=d"(second),"+D"(arg)
   : [target] "r"(native_record12) : "rcx","rsi","r8","r9","r10","r11","memory","cc");
  request.result3=second>>32;break;
 }
 case 26: {
  word argument=0xdeadbeef00000000UL|(unsigned)(x^0x80000000UL),raw;
  asm volatile("call *%[target]" : "=a"(raw),"+D"(argument)
   : [target] "r"(entry) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result=(word)(long)(int)raw;request.result2=raw>>32;break;
 }
 case 25: {
  word (*fn)(signed char a,unsigned char b,short c,unsigned short d,_Bool e,unsigned char f,signed char g,unsigned short h)=(void *)entry;request.result=fn((signed char)(x+0x80),(unsigned char)(x+0x81),(short)(x+0x8002),(unsigned short)(x+0x8003),(_Bool)(x&1),(unsigned char)(x+5),(signed char)(x+0x86),(unsigned short)(x+0x8007));break;
 }
 case 24: {
  /* Test-only native invocation: upper RDI bits are intentionally unrelated
   * to the int argument. The source C ABI supplies only its low word. */
  word argument=0xfedcba9800000000UL | (unsigned)(x^0x80000000UL),result;
  asm volatile("call *%[target]" : "=a"(result),"+D"(argument)
   : [target] "r"(entry) : "rcx","rdx","rsi","r8","r9","r10","r11","memory","cc");
  request.result=result;break;
 }
 case 20: {
  word (*fn)(word,word,word,word,word,abi_u128,word)=(void *)entry;
  request.result=fn(x,x+1,x+2,x+3,x+4,((abi_u128)(x+6)<<64)|(x+5),x+7);break;
 }
 }
 error = copy_to_user((void __user *)address, &request, sizeof(request)) ? -EFAULT : 0;
out:
 bpf_prog_put(program);return error;
}
static const struct file_operations stack_fops = {.owner=THIS_MODULE,.unlocked_ioctl=stack_ioctl};
static struct miscdevice stack_device = {.minor=MISC_DYNAMIC_MINOR,.name="p_native_stack",.fops=&stack_fops};
BTF_KFUNCS_START(stack_ids)
BTF_ID_FLAGS(func,compiled7)
BTF_ID_FLAGS(func,compiled10)
BTF_ID_FLAGS(func,compiled_byval)
BTF_ID_FLAGS(func,compiled_rollback)
BTF_ID_FLAGS(func,compiled_sret)
BTF_ID_FLAGS(func,compiled_pairarg)
BTF_ID_FLAGS(func,compiled_packed)
BTF_ID_FLAGS(func,compiled_pair)
BTF_ID_FLAGS(func,compiled_void)
BTF_ID_FLAGS(func,compiled_alignment)
BTF_ID_FLAGS(func,compiled_pointer)
/* This ordinary Native global deliberately has no registered kfunc protocol. */
BTF_ID_FLAGS(func,compiled_va_gp)
BTF_ID_FLAGS(func,compiled_va_byval)
BTF_ID_FLAGS(func,compiled_va_result)
BTF_ID_FLAGS(func,native_packed_input)
BTF_ID_FLAGS(func,compiled_ptr_fields)
BTF_ID_FLAGS(func,compiled_ptr_fields_stack)
BTF_ID_FLAGS(func,compiled_packed_input)
BTF_ID_FLAGS(func,compiled_packed_input_stack)
BTF_ID_FLAGS(func,native_word32_echo)
/* Address-taken through a __ksym extern, so libbpf resolves them by name
   from this set; a symbol present in module BTF but absent here fails the
   whole program with "failed to find BTF for extern". */
BTF_ID_FLAGS(func,native_symbol_echo)
BTF_ID_FLAGS(func,native_symbol_other)
BTF_ID_FLAGS(func,compiled_symbol_call)
BTF_ID_FLAGS(func,compiled_symbol_choice)
BTF_ID_FLAGS(func,compiled_field_call)
BTF_ID_FLAGS(func,compiled_mixed_callx)

BTF_ID_FLAGS(func,compiled_named32)
BTF_ID_FLAGS(func,compiled_named32_forward)
BTF_ID_FLAGS(func,compiled_subword)
BTF_ID_FLAGS(func,compiled_int_result)
BTF_ID_FLAGS(func,native_int_result)
BTF_ID_FLAGS(func,compiled_fields)
BTF_ID_FLAGS(func,native_fields)
BTF_ID_FLAGS(func,compiled_wide_fields)
BTF_ID_FLAGS(func,native_wide_fields)
BTF_ID_FLAGS(func,compiled_fields_stack)
BTF_ID_FLAGS(func,compiled_wide_fields_stack)
BTF_ID_FLAGS(func,compiled_union8)
BTF_ID_FLAGS(func,native_union8)
BTF_ID_FLAGS(func,compiled_union16)
BTF_ID_FLAGS(func,native_union16)
BTF_ID_FLAGS(func,compiled_union8_stack)
BTF_ID_FLAGS(func,compiled_union16_stack)
BTF_ID_FLAGS(func,compiled_gap)
BTF_ID_FLAGS(func,native_gap)
BTF_ID_FLAGS(func,compiled_tail)
BTF_ID_FLAGS(func,native_tail)
BTF_ID_FLAGS(func,compiled_gap_stack)
BTF_ID_FLAGS(func,compiled_tail_stack)
BTF_ID_FLAGS(func,compiled_record_arg3)
BTF_ID_FLAGS(func,native_record_consume3)
BTF_ID_FLAGS(func,compiled_record_arg4)
BTF_ID_FLAGS(func,native_record_consume4)
BTF_ID_FLAGS(func,compiled_record_arg11)
BTF_ID_FLAGS(func,native_record_consume11)
BTF_ID_FLAGS(func,compiled_record_arg12)
BTF_ID_FLAGS(func,native_record_consume12)
BTF_ID_FLAGS(func,compiled_record3)
BTF_ID_FLAGS(func,native_record3)
BTF_ID_FLAGS(func,compiled_record4)
BTF_ID_FLAGS(func,native_record4)
BTF_ID_FLAGS(func,compiled_record11)
BTF_ID_FLAGS(func,native_record11)
BTF_ID_FLAGS(func,compiled_record12)
BTF_ID_FLAGS(func,native_record12)

BTF_ID_FLAGS(func,compiled_s8_result)
BTF_ID_FLAGS(func,native_s8_result)
BTF_ID_FLAGS(func,compiled_u8_result)
BTF_ID_FLAGS(func,native_u8_result)
BTF_ID_FLAGS(func,compiled_s16_result)
BTF_ID_FLAGS(func,native_s16_result)
BTF_ID_FLAGS(func,compiled_u16_result)
BTF_ID_FLAGS(func,native_u16_result)
BTF_ID_FLAGS(func,compiled_bool_result)
BTF_ID_FLAGS(func,native_bool_result)

BTF_ID_FLAGS(func,compiled_va_narrow)
BTF_ID_FLAGS(func,compiled_va_narrow_stack)
BTF_ID_FLAGS(func,compiled_va_stack)
BTF_ID_FLAGS(func,compiled_empty_union_argument)
BTF_ID_FLAGS(func,compiled_empty_union_result)
BTF_ID_FLAGS(func,compiled_empty_union_stack)
BTF_ID_FLAGS(func,compiled_empty_argument)
BTF_ID_FLAGS(func,compiled_empty_result)
BTF_ID_FLAGS(func,compiled_int128)
BTF_ID_FLAGS(func,compiled_pair_stack)
BTF_ID_FLAGS(func,compiled_int128_stack)
BTF_ID_FLAGS(func,compiled_aligned_stack)
BTF_ID_FLAGS(func,compiled_int128_rollback)
BTF_ID_FLAGS(func,native_stack_alignment)
BTF_ID_FLAGS(func,native_sleep_value,KF_SLEEPABLE)
BTF_ID_FLAGS(func,stack_operations_get)
BTF_KFUNCS_END(stack_ids)
static const struct btf_kfunc_id_set stack_set={.owner=THIS_MODULE,.set=&stack_ids};
static int __init stack_init(void)
{
 int err=register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL,&stack_set);
 if(!err)err=register_btf_kfunc_id_set(BPF_PROG_TYPE_TRACING,&stack_set);
 return err ? err : misc_register(&stack_device);
}
static void __exit stack_exit(void) { misc_deregister(&stack_device); }
module_init(stack_init);
module_exit(stack_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("P native stack ABI execution fixture");
