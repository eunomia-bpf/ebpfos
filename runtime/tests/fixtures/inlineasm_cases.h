/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* The same source is compiled natively and through the LLVM BPF backend. */
#ifndef INLINEASM_CASES_H
#define INLINEASM_CASES_H
struct inlineasm_input {
	unsigned long value, words[2], counter;
	unsigned long (*operation)(unsigned long);
	unsigned char copy_source[128], copy_target[128];
};
struct static_key_false;
extern struct static_key_false inlineasm_codegen_key;
#define INLINEASM_CASE_LIST(X) \
	X(binding) X(register_map) X(register_pressure) X(register_call_pressure) X(scratch_goto) X(flag_goto) X(memory_high) X(atomic) \
	X(barrier) X(irq) X(cpuid) X(msr) X(msr_safe_read) X(msr_safe_write) X(static_key) X(alternative) X(sections) X(exception) X(readonly_literal) \
	X(constraint_columns) X(high_byte) X(legacy_registers) X(accumulator_choice) X(fixed_high_aliases) \
	X(wide_accumulator_pair) X(wide_pair_goto) X(wide_register_group) X(named_registers) X(vector_clobber) \
	X(vector_operands) X(vector_early) X(vector_goto) X(float_operands) X(double_operands) X(vector_bytes) \
	X(x87_abs) X(x87_add) X(x87_generic) X(x87_push) X(x87_sincos) X(x87_status) \
	X(x87_aliases) X(x87_extended) X(x87_extended_goto) X(indirect_call) X(modifier_fallback) \
	X(full_register_name) X(x87_input_goto) X(aligned_frame) X(alignstack) X(frame_addresses) \
	X(bit_scan) X(bit_reverse) X(bit_leading) X(bit_test) X(timestamp_fenced) X(timestamp_optional_aux) \
	X(counter_width) X(xcr_width) X(xcr_restore) \
	X(random_word) X(random_double) X(seed_double) \
	X(fs_base_width) X(fs_base_read) X(gs_base_read) X(fs_base_restore) X(gs_base_restore) \
	X(preserving_thunk) X(preserving_notrace_thunk) \
	X(store_gdt) X(store_idt) X(reload_gdt) X(reload_idt) \
	X(absolute_gs_counter) X(absolute_gs_exchange) X(identity_goto) X(stack_barrier) X(halt) \
	X(store_byte) X(store_half) X(store_word) X(store_double) \
	X(store_imm_byte) X(store_imm_half) X(store_imm_word) X(store_imm_double) \
	X(load_byte) X(load_half) X(load_word) X(load_double) X(merge_byte) X(merge_half) \
	X(nofault_byte) X(nofault_half) X(nofault_word) X(nofault_double) \
	X(nofault_byte_error) X(nofault_half_error) X(nofault_word_error) X(nofault_double_error) \
	X(exchange_pointer) X(compare_pointer_success) X(compare_pointer_failure) \
	X(compare_word_success) X(compare_word_failure) X(exchange_add_half) X(and_half) \
	X(compare_dword_success) X(compare_dword_failure) \
	X(compare_recovery_success) X(compare_recovery_failure) X(compare_recovery_error) \
	X(bit_string_set) X(bit_string_clear) X(bit_string_flip) X(bit_string_test) \
	X(bit_string_half) X(bit_string_word) X(bit_string_stack) X(exchange_add_stack) \
	X(readonly_address) X(readonly_half) \
	X(fault_read_byte) X(fault_read_half) X(fault_read_word) X(fault_read_double) \
	X(fault_read_error) X(fault_read_checked) \
	X(fault_write_byte) X(fault_write_half) X(fault_write_word) X(fault_write_double) \
	X(fault_write_checked) X(fault_write_error) \
	X(string_copy) X(string_store) X(string_copy_fault) X(string_store_fault) X(string_zero) \
	X(string_copy_count) X(string_store_count) X(string_copy_fault_count) X(string_store_fault_count) \
	X(string_call_copy) X(string_call_fill) X(string_call_partial_fault)
/* The shared native/JIT wrapper passes the address of its live input object. */
#define INLINEASM_CONTEXT(name) struct inlineasm_input *name __attribute__((btf_decl_tag("arg:nonnull")))
#define INLINEASM_DECLARE(name) unsigned long inlineasm_case_##name(INLINEASM_CONTEXT(context));
INLINEASM_CASE_LIST(INLINEASM_DECLARE)
#undef INLINEASM_DECLARE
#define INLINEASM_FN __attribute__((__noinline__, __used__, __no_instrument_function__)) unsigned long

/* Compare the deterministic high-half property, rather than timestamps from
 * separate calls. One alternative is always active; the other is inactive.
 * CX is a clobber, not a claimed zero-extended output on the RDTSC arm.
 */
#define INLINEASM_TIMESTAMP(name, feature, replacement) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long low, high; \
	asm volatile("1: rdtsc; nop; nop; nop\n2:\n" \
		".pushsection .altinstructions,\"a\"\n.long 1b-.,3f-.\n.long " feature "\n.byte 2b-1b,4f-3f\n.popsection\n" \
		".pushsection .altinstr_replacement,\"ax\"\n3: " replacement "\n4:\n.popsection\n" \
		: "=a"(low), "=d"(high) : : "rcx", "memory"); \
	return (low | high) >> 32; \
}
INLINEASM_TIMESTAMP(timestamp_fenced, "117", "lfence; rdtsc")
INLINEASM_TIMESTAMP(timestamp_optional_aux, "117 | (1 << 16)", "rdtscp")
#undef INLINEASM_TIMESTAMP

/* Return 3 when the selected hardware facility is absent. Return 1 after
 * actual execution with the expected lane or restored-state property. This
 * lets the raw CPU observations distinguish execution from a skipped arm.
 */
static __attribute__((always_inline)) inline unsigned long inlineasm_cpu_leaf(unsigned leaf)
{
	unsigned long a, b, c, d;
	asm volatile("cpuid" : "=a"(a), "=b"(b), "=c"(c), "=d"(d)
		: "0"(leaf), "2"(0) : "cc");
	return leaf == 1 ? c : leaf == 7 ? b : a;
}

/* Independent entropy draws need not agree. Compare their architectural
 * failure-zero and dword upper-lane properties instead. Return 3 for an
 * unavailable feature; 0 is actual execution with the expected properties.
 */
#define INLINEASM_ENTROPY(name, instruction, leaf, feature, narrow) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long value; \
	_Bool success; \
	if ((leaf == 7 && inlineasm_cpu_leaf(0) < 7) || \
	    !(inlineasm_cpu_leaf(leaf) & (1UL << feature))) \
		return 3; \
	asm volatile(instruction : "=r"(value), "=@ccc"(success) : : "cc"); \
	return (!success && value != 0) || (narrow && (value >> 32) != 0); \
}
INLINEASM_ENTROPY(random_word, "rdrand %k0", 1, 30, 1)
INLINEASM_ENTROPY(random_double, "rdrand %0", 1, 30, 0)
INLINEASM_ENTROPY(seed_double, "rdseed %0", 7, 18, 0)
#undef INLINEASM_ENTROPY

static __attribute__((always_inline)) inline int inlineasm_fsgs_enabled(void)
{
	unsigned long control;
	if (inlineasm_cpu_leaf(0) < 7 || !(inlineasm_cpu_leaf(7) & 1))
		return 0;
	asm volatile("movq %%cr4,%0" : "=r"(control));
	return !!(control & (1UL << 16));
}

/* The existing harness pins migration and enters its FPU test context.
 * A base write restores exactly the value read from that same CPU.
 */
INLINEASM_FN inlineasm_case_fs_base_width(INLINEASM_CONTEXT(input))
{
	unsigned long base;
	if (!inlineasm_fsgs_enabled())
		return 3;
	asm volatile("rdfsbase %k0" : "=r"(base));
	return 1 + (base >> 32);
}

#define INLINEASM_BASE_READ(name, instruction, msr) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long base, low, high; \
	if (!inlineasm_fsgs_enabled()) \
		return 3; \
	asm volatile(instruction " %0" : "=r"(base)); \
	asm volatile("rdmsr" : "=a"(low), "=d"(high) : "c"(msr)); \
	return base == (low | (high << 32)) ? 1 : 2; \
}
INLINEASM_BASE_READ(fs_base_read, "rdfsbase", 0xc0000100U)
INLINEASM_BASE_READ(gs_base_read, "rdgsbase", 0xc0000101U)
#undef INLINEASM_BASE_READ

#define INLINEASM_BASE_RESTORE(name, read, write) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long base, after; \
	if (!inlineasm_fsgs_enabled()) \
		return 3; \
	asm volatile(read " %0" : "=r"(base)); \
	asm volatile(write " %0" : : "r"(base) : "memory"); \
	asm volatile(read " %0" : "=r"(after)); \
	return base == after ? 1 : 2; \
}
INLINEASM_BASE_RESTORE(fs_base_restore, "rdfsbase", "wrfsbase")
INLINEASM_BASE_RESTORE(gs_base_restore, "rdgsbase", "wrgsbase")
#undef INLINEASM_BASE_RESTORE

INLINEASM_FN inlineasm_case_counter_width(INLINEASM_CONTEXT(input))
{
	unsigned long low, high;
	if (inlineasm_cpu_leaf(0) < 10)
		return 3;
	unsigned long counters = inlineasm_cpu_leaf(10);
	if (!(counters & 255) || !(counters & 0xff00))
		return 3;
	asm volatile("rdpmc" : "=a"(low), "=d"(high) : "c"(0));
	return 1 + (low >> 32) + (high >> 32);
}

INLINEASM_FN inlineasm_case_xcr_width(INLINEASM_CONTEXT(input))
{
	unsigned long low, high;
	if (!(inlineasm_cpu_leaf(1) & (1UL << 27)))
		return 3;
	asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
	return 1 + (low >> 32) + (high >> 32);
}

INLINEASM_FN inlineasm_case_xcr_restore(INLINEASM_CONTEXT(input))
{
	unsigned long low, high, after_low, after_high;
	if (!(inlineasm_cpu_leaf(1) & (1UL << 27)))
		return 3;
	asm volatile("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
	asm volatile("xsetbv" : : "a"(low), "d"(high), "c"(0) : "memory");
	asm volatile("xgetbv" : "=a"(after_low), "=d"(after_high) : "c"(0));
	return low == after_low && high == after_high ? 1 : 2;
}

/* The native exception handler writes -EIO into the whole named register.
 * Alternate valid EFER access and a reserved MSR to observe both paths. A
 * successful write restores exactly the EFER value just read on this CPU.
 */
#define INLINEASM_MSR_SAFE_METADATA(type) \
	".pushsection __ex_table,\"a\"\n.balign 4\n.long 1b-.,2b-.\n.long " type " + (8 << 8)\n.popsection\n"
INLINEASM_FN inlineasm_case_msr_safe_read(INLINEASM_CONTEXT(input))
{
	unsigned long low, high;
	register unsigned long error asm("r8");
	unsigned int index = input->value & 1 ? 0xc0000080U : 0xffffffffU;

	asm volatile("1: rdmsr; xorl %k[error],%k[error]\n2:\n"
		INLINEASM_MSR_SAFE_METADATA("11")
		: [error] "=r"(error), "=a"(low), "=d"(high) : "c"(index) : "cc");
	return error;
}
INLINEASM_FN inlineasm_case_msr_safe_write(INLINEASM_CONTEXT(input))
{
	unsigned long low, high;
	register unsigned long error asm("r8");
	unsigned int index = input->value & 1 ? 0xc0000080U : 0xffffffffU;

	asm volatile("rdmsr" : "=a"(low), "=d"(high) : "c"(0xc0000080U));
	asm volatile("1: wrmsr; xorl %k[error],%k[error]\n2:\n"
		INLINEASM_MSR_SAFE_METADATA("10")
		: [error] "=r"(error) : "a"(low), "d"(high), "c"(index) : "memory", "cc");
	return error;
}
#undef INLINEASM_MSR_SAFE_METADATA

/* Linux enters these fragments with DF clear. The same original C and
 * exception metadata run natively and through the production native record.
 */
#define INLINEASM_STRING_FAULT \
	".pushsection __ex_table,\"a\"\n.balign 4\n.long 1b-.,2b-.\n.long 3\n.popsection\n"
/* Count variants expose remaining RCX directly to the range/tnum check. */
#define INLINEASM_STRING_COPY(name, metadata, progress) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long previous = input->words[0]; \
	void *to = &input->counter; \
	const void *from = &input->words[1]; \
	unsigned long count = input->value % 9; \
	asm volatile("1: rep movsb\n2:\n" metadata : "+D"(to), "+S"(from), "+c"(count) : : "memory"); \
	return progress ? input->counter ^ previous ^ count ^ ((unsigned long)to-(unsigned long)&input->counter) : count; \
}
INLINEASM_STRING_COPY(string_copy, "", 1)
INLINEASM_STRING_COPY(string_copy_fault, INLINEASM_STRING_FAULT, 1)
INLINEASM_STRING_COPY(string_copy_count, "", 0)
INLINEASM_STRING_COPY(string_copy_fault_count, INLINEASM_STRING_FAULT, 0)
#undef INLINEASM_STRING_COPY
#define INLINEASM_STRING_STORE(name, metadata, progress) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long previous = input->words[0]; \
	void *to = &input->counter; \
	unsigned long count = input->value % 9; \
	asm volatile("1: rep stosb\n2:\n" metadata : "+D"(to), "+c"(count) : "a"(input->value) : "memory"); \
	return progress ? input->counter ^ previous ^ count ^ ((unsigned long)to-(unsigned long)&input->counter) : count; \
}
INLINEASM_STRING_STORE(string_store, "", 1)
INLINEASM_STRING_STORE(string_store_fault, INLINEASM_STRING_FAULT, 1)
INLINEASM_STRING_STORE(string_store_count, "", 0)
INLINEASM_STRING_STORE(string_store_fault_count, INLINEASM_STRING_FAULT, 0)
#undef INLINEASM_STRING_STORE
#undef INLINEASM_STRING_FAULT
INLINEASM_FN inlineasm_case_string_zero(INLINEASM_CONTEXT(input))
{
	void *to = (void *)input->value;
	const void *from = to;
	unsigned long count = 0;
	asm volatile("rep movsb" : "+D"(to), "+S"(from), "+c"(count) : : "memory");
	return count ^ (unsigned long)to ^ (unsigned long)from;
}

#define INLINEASM_STRING_ACTIVE(operation, callee) \
	"1: " operation "\nnop; nop; nop\n2:\n" \
	".pushsection .altinstr_replacement,\"ax\"\n3: call " callee "\n4:\n.popsection\n" \
	".pushsection .altinstructions,\"a\"\n.long 1b-.,3b-.\n.long 117\n.byte 5,4b-3b\n.popsection\n" \
	".pushsection __ex_table,\"a\"\n.balign 4\n.long 1b-.,2b-.\n.long 3\n.popsection\n"
#define INLINEASM_STRING_CALL(name, fill) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long value = input->value, count = value % 129, checksum = 0; \
	volatile unsigned char *source = input->copy_source, *target = input->copy_target; \
	for (unsigned i = 0; i < 128; ++i) { \
		source[i] = value + i; \
		target[i] = value ^ (i * 7); \
	} \
	void *to = input->copy_target; \
	const void *from = input->copy_source; \
	if (fill) \
		asm volatile(INLINEASM_STRING_ACTIVE("rep stosb", "rep_stos_alternative") \
			: "+D"(to), "+c"(count) : "a"(value) : "memory", "cc"); \
	else \
		asm volatile(INLINEASM_STRING_ACTIVE("rep movsb", "rep_movs_alternative") \
			: "+D"(to), "+S"(from), "+c"(count) : : "rax", "memory", "cc"); \
	for (unsigned i = 0; i < 128; ++i) \
		checksum = (checksum << 1) ^ target[i]; \
	return checksum ^ count; \
}
INLINEASM_STRING_CALL(string_call_copy, 0)
INLINEASM_STRING_CALL(string_call_fill, 1)
INLINEASM_FN inlineasm_case_string_call_partial_fault(INLINEASM_CONTEXT(input))
{
	void *to = input->copy_target;
	const void *from = (const void *)(input->words[0] - 8);
	unsigned long count = input->value % 129;
	asm volatile(INLINEASM_STRING_ACTIVE("rep movsb", "rep_movs_alternative")
		: "+D"(to), "+S"(from), "+c"(count) : : "rax", "memory", "cc");
	return count;
}
#undef INLINEASM_STRING_CALL
#undef INLINEASM_STRING_ACTIVE

register unsigned long inlineasm_native_sp asm("rsp");
register unsigned long inlineasm_native_fp asm("rbp");
register unsigned int inlineasm_native_esp asm("esp");
register unsigned int inlineasm_native_ebp asm("ebp");

typedef unsigned long inlineasm_vector __attribute__((vector_size(16)));
typedef unsigned int inlineasm_words __attribute__((vector_size(16)));
typedef unsigned char inlineasm_bytes __attribute__((vector_size(16)));
#define INLINEASM_SSE __attribute__((target("sse2")))

typedef union { double value; unsigned long bits; } inlineasm_double;
typedef union {
	long double value;
	struct { unsigned long fraction; unsigned short exponent; } raw;
} inlineasm_extended;

struct inlineasm_descriptor {
	unsigned short limit;
	unsigned long base;
} __attribute__((packed));

#define INLINEASM_STORE(name, type, operation) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	asm volatile(operation : "=m"(*(type *)&input->words[0]) : "r"(input->value)); \
	return input->words[0]; \
}
INLINEASM_STORE(store_byte, unsigned char, "movb %b1,%0")
INLINEASM_STORE(store_half, unsigned short, "movw %w1,%0")
INLINEASM_STORE(store_word, unsigned int, "movl %k1,%0")
INLINEASM_STORE(store_double, unsigned long, "movq %1,%0")
#undef INLINEASM_STORE
#define INLINEASM_STORE_IMM(name, type, operation) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	asm volatile(operation : "=m"(*(type *)&input->words[0])); \
	return input->words[0]; \
}
INLINEASM_STORE_IMM(store_imm_byte, unsigned char, "movb $-2,%0")
INLINEASM_STORE_IMM(store_imm_half, unsigned short, "movw $-2,%0")
INLINEASM_STORE_IMM(store_imm_word, unsigned int, "movl $-2,%0")
INLINEASM_STORE_IMM(store_imm_double, unsigned long, "movq $-2147483648,%0")
#undef INLINEASM_STORE_IMM

#define INLINEASM_LOAD(name, type, operation) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	type result; \
	asm volatile(operation : "=r"(result) : "m"(*(type *)&input->words[0])); \
	return (unsigned long)result; \
}
INLINEASM_LOAD(load_byte, unsigned char, "movb %1,%b0")
INLINEASM_LOAD(load_half, unsigned short, "movw %1,%w0")
INLINEASM_LOAD(load_word, unsigned int, "movl %1,%k0")
INLINEASM_LOAD(load_double, unsigned long, "movq %1,%0")
#undef INLINEASM_LOAD

/* The exception edge leaves the output untouched and returns a separate
 * error. Each width has live-data and real-fault forms; keeping the two
 * addresses separate avoids a compiler-selected pointer bitmask before
 * the actual instruction under test. The error forms use the harness's
 * existing kernel guard page: SMAP makes a null user address fatal before
 * Linux consults the exception table. Narrow MOVs preserve upper lanes.
 */
#define INLINEASM_NOFAULT(name, operation, source) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long value = input->value; \
	const void *address = (source); \
	asm goto volatile("1: " operation "\n" \
		".pushsection __ex_table,\"a\"\n.balign 4\n" \
		".long 1b-.,%l[fault]-.\n.long 3\n.popsection\n" \
		: "+r"(value) : "r"(address) : "memory" : fault); \
	return value; \
fault: \
	return (unsigned long)-14; \
}
INLINEASM_NOFAULT(nofault_byte, "movb (%1),%b0", &input->words[0])
INLINEASM_NOFAULT(nofault_half, "movw (%1),%w0", &input->words[0])
INLINEASM_NOFAULT(nofault_word, "movl (%1),%k0", &input->words[0])
INLINEASM_NOFAULT(nofault_double, "movq (%1),%0", &input->words[0])
INLINEASM_NOFAULT(nofault_byte_error, "movb (%1),%b0", (void *)input->words[0])
INLINEASM_NOFAULT(nofault_half_error, "movw (%1),%w0", (void *)input->words[0])
INLINEASM_NOFAULT(nofault_word_error, "movl (%1),%k0", (void *)input->words[0])
INLINEASM_NOFAULT(nofault_double_error, "movq (%1),%0", (void *)input->words[0])
#undef INLINEASM_NOFAULT
#define INLINEASM_MERGE(name, type, operation) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long result = input->value; \
	asm volatile(operation : "+r"(result) : "m"(*(type *)&input->words[0])); \
	return result; \
}
INLINEASM_MERGE(merge_byte, unsigned char, "movb %1,%b0")
INLINEASM_MERGE(merge_half, unsigned short, "movw %1,%w0")
#undef INLINEASM_MERGE

INLINEASM_FN inlineasm_case_exchange_pointer(INLINEASM_CONTEXT(input))
{
	unsigned long (*previous)(unsigned long) = input->operation;
	asm volatile("xchgq %0,%1" : "+a"(previous), "+m"(input->operation) : : "memory");
	return previous(input->value);
}
#define INLINEASM_COMPARE_POINTER(name, matching) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long (*replacement)(unsigned long) = input->operation; \
	unsigned long (*previous)(unsigned long) = matching ? replacement : 0; \
	_Bool success; \
	asm volatile("lock; cmpxchgq %3,%2" : "=@ccz"(success), "+a"(previous), "+m"(input->operation) \
		: "r"(replacement) : "memory"); \
	return previous(input->value) ^ success; \
}
INLINEASM_COMPARE_POINTER(compare_pointer_success, 1)
INLINEASM_COMPARE_POINTER(compare_pointer_failure, 0)
#undef INLINEASM_COMPARE_POINTER
#define INLINEASM_COMPARE_WORD(name, matching) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long previous = input->value ^ !(matching); \
	_Bool success; \
	input->counter = input->value; \
	asm volatile("lock; cmpxchgq %3,%2" : "=@ccz"(success), "+a"(previous), "+m"(input->counter) \
		: "r"(input->words[0]) : "memory"); \
	return previous ^ input->counter ^ success; \
}
INLINEASM_COMPARE_WORD(compare_word_success, 1)
INLINEASM_COMPARE_WORD(compare_word_failure, 0)
#undef INLINEASM_COMPARE_WORD

/* A dword CMPXCHG compares only EAX. Seed its upper lane explicitly so
 * the processor comparison and return-state membership check observe the
 * full accumulator on both equality and mismatch paths.
 */
#define INLINEASM_COMPARE_DWORD(name, matching) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long previous = input->value | (1UL << 63); \
	input->counter = previous + (matching ? 0 : 1); \
	asm volatile("lock; cmpxchgl %k2,%1" \
		: "+a"(previous), "+m"(*(unsigned int *)&input->counter) \
		: "r"(input->words[1]) : "memory", "cc"); \
	return previous; \
}
INLINEASM_COMPARE_DWORD(compare_dword_success, 1)
INLINEASM_COMPARE_DWORD(compare_dword_failure, 0)
#undef INLINEASM_COMPARE_DWORD

/* The local IMM_REG handler writes full-width -EFAULT to RDX. On the
 * normal path the error register keeps its high lane. The destination is
 * the fixture's typed live storage; no arbitrary address gains authority.
 */
#define INLINEASM_COMPARE_RECOVERY(name, matching, return_error) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	unsigned long previous = input->value | (1UL << 63); \
	unsigned long error = input->words[0] | (1UL << 63); \
	input->counter = previous + (matching ? 0 : 1); \
	asm volatile("1: lock; cmpxchgl %k3,(%2)\n2:\n" \
		".pushsection __ex_table,\"a\"\n.balign 4\n" \
		".long 1b-.,2b-.\n.long 17 | (2 << 8) | (0xfff2 << 16)\n.popsection\n" \
		: "+a"(previous), "+d"(error) : "r"(&input->counter), "r"(input->words[1]) \
		: "memory", "cc"); \
	return return_error ? error : previous; \
}
INLINEASM_COMPARE_RECOVERY(compare_recovery_success, 1, 0)
INLINEASM_COMPARE_RECOVERY(compare_recovery_failure, 0, 0)
INLINEASM_COMPARE_RECOVERY(compare_recovery_error, 1, 1)
#undef INLINEASM_COMPARE_RECOVERY

/* The signed bit index spans neighboring words on both sides of the base.
 * The initialized source buffer supplies different old bits and the shared
 * harness compares its complete memory effects against the Native oracle.
 */
#define INLINEASM_BIT_STRING(name, operation, index_operand) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	long index = (long)(input->value & 255) - 128; \
	_Bool previous; \
	asm volatile(operation " " index_operand ",(%1)" \
		: "=@ccc"(previous) : "r"(input->copy_source + 16), "r"(index) \
		: "memory"); \
	return previous; \
}
INLINEASM_BIT_STRING(bit_string_set, "lock; btsq", "%2")
INLINEASM_BIT_STRING(bit_string_clear, "lock; btrq", "%2")
INLINEASM_BIT_STRING(bit_string_flip, "lock; btcq", "%2")
INLINEASM_BIT_STRING(bit_string_test, "btq", "%2")
INLINEASM_BIT_STRING(bit_string_half, "lock; btsw", "%w2")
INLINEASM_BIT_STRING(bit_string_word, "lock; btsl", "%k2")
#undef INLINEASM_BIT_STRING

INLINEASM_FN inlineasm_case_bit_string_stack(INLINEASM_CONTEXT(input))
{
	unsigned long words[4] = { input->value, input->words[1], 0, 0 };
	unsigned long index = input->value & 255;

	asm volatile("lock; btsq %1,(%0)" : : "r"(words), "r"(index) : "memory", "cc");
	return words[0] ^ words[1] ^ words[2] ^ words[3];
}
INLINEASM_FN inlineasm_case_exchange_add_stack(INLINEASM_CONTEXT(input))
{
	unsigned int value = input->value, cell = value;

	asm volatile("lock; xaddl %0,%1" : "+r"(value), "+m"(cell) : : "cc");
	return ((unsigned long)value << 32) | cell;
}
INLINEASM_FN inlineasm_case_exchange_add_half(INLINEASM_CONTEXT(input))
{
	unsigned long value = input->value;
	asm volatile("lock; xaddw %w0,%1" : "+r"(value), "+m"(*(unsigned short *)&input->counter) : : "memory", "cc");
	return value ^ input->counter;
}
INLINEASM_FN inlineasm_case_and_half(INLINEASM_CONTEXT(input))
{
	_Bool zero;
	asm volatile("andw $-2,%1" : "=@ccz"(zero), "+m"(*(unsigned short *)&input->counter) : : "memory");
	return input->counter ^ zero;
}
INLINEASM_FN inlineasm_case_readonly_address(INLINEASM_CONTEXT(input))
{
	const unsigned char *address;
	asm volatile("leaq %c1(%%rip),%0" : "=r"(address) : "i"("native literal!!" + 2));
	return address[input->value & 7];
}
INLINEASM_FN inlineasm_case_readonly_half(INLINEASM_CONTEXT(input))
{
	unsigned long value;
	asm volatile("leaq %c1(%%rip),%0; movzwq (%0,%2),%0" : "=&r"(value)
		: "i"("native literal!!"), "r"(input->value & 15) : "memory");
	return value;
}
#define INLINEASM_FAULT_READ(name, operation, address) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	int error; \
	unsigned long value; \
	unsigned long previous = input->words[0]; \
	asm volatile("call " operation : "=a"(error), "=d"(value), "+r"(inlineasm_native_sp) \
		: "0"((unsigned long)(address)) : "memory", "cc"); \
	return (unsigned long)(unsigned int)error ^ value ^ previous; \
}
/* The unchecked bodies read a mapped fixture word to test successful data
 * transfer. The checked forms cover fault recovery and unsigned errno use.
 */
INLINEASM_FAULT_READ(fault_read_byte, "__get_user_nocheck_1", &input->words[1])
INLINEASM_FAULT_READ(fault_read_half, "__get_user_nocheck_2", &input->words[1])
INLINEASM_FAULT_READ(fault_read_word, "__get_user_nocheck_4", &input->words[1])
INLINEASM_FAULT_READ(fault_read_double, "__get_user_nocheck_8", &input->words[1])
INLINEASM_FAULT_READ(fault_read_error, "__get_user_8", 0)
INLINEASM_FAULT_READ(fault_read_checked, "__get_user_1", input->value)
#undef INLINEASM_FAULT_READ

#define INLINEASM_FAULT_WRITE(name, operation, address) \
INLINEASM_FN inlineasm_case_##name(INLINEASM_CONTEXT(input)) \
{ \
	int error; \
	unsigned long previous = input->words[0]; \
	asm volatile("call " operation : "=c"(error), "+r"(inlineasm_native_sp) \
		: "0"((unsigned long)(address)), "a"(input->value) : "rbx", "memory", "cc"); \
	return (unsigned long)(unsigned int)error ^ previous ^ input->words[0]; \
}
INLINEASM_FAULT_WRITE(fault_write_byte, "__put_user_nocheck_1", &input->words[0])
INLINEASM_FAULT_WRITE(fault_write_half, "__put_user_nocheck_2", &input->words[0])
INLINEASM_FAULT_WRITE(fault_write_word, "__put_user_nocheck_4", &input->words[0])
INLINEASM_FAULT_WRITE(fault_write_double, "__put_user_nocheck_8", &input->words[0])
/* Checked kernel addresses clamp to -1: both the errno and unchanged word
 * are observations. The unchecked null address exercises its fault arm.
 */
INLINEASM_FAULT_WRITE(fault_write_checked, "__put_user_8", &input->words[0])
INLINEASM_FAULT_WRITE(fault_write_error, "__put_user_nocheck_8", 0)
#undef INLINEASM_FAULT_WRITE

INLINEASM_FN inlineasm_case_stack_barrier(INLINEASM_CONTEXT(input))
{
	asm volatile("lock; addl $0,-4(%%rsp)" : : : "memory", "cc");
	return input->value;
}
INLINEASM_FN inlineasm_case_halt(INLINEASM_CONTEXT(input))
{
	/* The existing process-context harness enters with IRQs enabled. */
	asm volatile("hlt" : : : "memory");
	return input->value;
}

INLINEASM_FN inlineasm_case_absolute_gs_counter(INLINEASM_CONTEXT(input))
{
	unsigned int value;
	asm volatile("incl %%gs:__preempt_count" : : : "memory", "cc");
	asm volatile("movl %%gs:__preempt_count,%0" : "=r"(value));
	asm volatile("decl %%gs:__preempt_count" : : : "memory", "cc");
	input->words[0] = value;
	return value;
}
INLINEASM_FN inlineasm_case_absolute_gs_exchange(INLINEASM_CONTEXT(input))
{
	unsigned int value = 1;
	asm volatile("lock; xaddl %0,%%gs:__preempt_count" : "+r"(value) : : "memory", "cc");
	asm volatile("subl $1,%%gs:__preempt_count" : : : "memory", "cc");
	input->words[0] = value;
	return value;
}

INLINEASM_FN inlineasm_case_identity_goto(INLINEASM_CONTEXT(input))
{
	unsigned long value;

	/* MOV32 clears the high half. LLVM retains the opaque asm result's
	 * branch; the ordinary verifier can prove that the goto is unvisited.
	 * Its retained ELF must still participate in symbol-shadow lookup.
	 */
	asm volatile("movl %%gs:__preempt_count,%k0" : "=r"(value));
	if (value >> 32)
		asm goto("jmp %l[unexpected]" : : : : unexpected);
	return value >> 32;
unexpected:
	return 1;
}

INLINEASM_FN inlineasm_case_store_gdt(INLINEASM_CONTEXT(input))
{
	struct inlineasm_descriptor *descriptor = (void *)input->words;
	asm volatile("sgdt %0" : "=m"(*descriptor));
	return descriptor->base ^ descriptor->limit;
}
INLINEASM_FN inlineasm_case_store_idt(INLINEASM_CONTEXT(input))
{
	struct inlineasm_descriptor *descriptor = (void *)input->words;
	asm volatile("sidt %0" : "=m"(*descriptor));
	return descriptor->base ^ descriptor->limit;
}
INLINEASM_FN inlineasm_case_reload_gdt(INLINEASM_CONTEXT(input))
{
	struct inlineasm_descriptor *descriptor = (void *)input->words;
	asm volatile("sgdt %0" : "=m"(*descriptor));
	asm volatile("lgdt %0" : : "m"(*descriptor));
	return descriptor->base ^ descriptor->limit;
}
INLINEASM_FN inlineasm_case_reload_idt(INLINEASM_CONTEXT(input))
{
	struct inlineasm_descriptor *descriptor = (void *)input->words;
	asm volatile("sidt %0" : "=m"(*descriptor));
	asm volatile("lidt %0" : : "m"(*descriptor));
	return descriptor->base ^ descriptor->limit;
}

INLINEASM_FN inlineasm_case_bit_scan(INLINEASM_CONTEXT(input))
{
	unsigned long result;
	asm volatile("tzcntq %1,%0" : "=r"(result) : "r"(input->value) : "cc");
	input->words[0] = result;
	return result;
}
INLINEASM_FN inlineasm_case_preserving_thunk(INLINEASM_CONTEXT(input))
{
	unsigned long before = input->value;
	asm volatile("call preempt_schedule_thunk" : "+r"(inlineasm_native_sp) : : "memory", "cc");
	input->words[0] = before;
	return before ^ input->counter;
}
INLINEASM_FN inlineasm_case_preserving_notrace_thunk(INLINEASM_CONTEXT(input))
{
	unsigned long before = input->value;
	asm volatile("call preempt_schedule_notrace_thunk" : "+r"(inlineasm_native_sp) : : "memory", "cc");
	input->words[0] = before;
	return before ^ input->counter;
}
INLINEASM_FN inlineasm_case_bit_reverse(INLINEASM_CONTEXT(input))
{
	/* A zero source may retain the old destination; its range is not 0..63. */
	unsigned long result = input->words[1];
	asm volatile("bsrq %1,%0" : "+r"(result) : "r"(input->value) : "cc");
	input->words[0] = result;
	return result;
}
INLINEASM_FN inlineasm_case_bit_leading(INLINEASM_CONTEXT(input))
{
	unsigned long result;
	asm volatile("lzcntq %1,%0" : "=r"(result) : "r"(input->value) : "cc");
	input->words[0] = result;
	return result;
}
INLINEASM_FN inlineasm_case_bit_test(INLINEASM_CONTEXT(input))
{
	unsigned char result;
	asm volatile("btq %2,%1" : "=@ccc"(result) : "m"(input->value), "r"((input->value >> 7) & 63) : "cc");
	input->words[0] = result;
	return result;
}

INLINEASM_FN inlineasm_case_indirect_call(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long result, argument = input->value;
	asm volatile("call %A2" : "=a"(result), "+D"(argument)
		: "r"(input->operation)
		: "rcx", "rdx", "rsi", "r8", "r9", "r10", "r11", "cc", "memory");
	input->words[0] = result;
	return result ^ input->counter;
}

INLINEASM_FN inlineasm_case_modifier_fallback(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long result = input->value, other = input->value ^ 0x55;
	asm volatile("addq %c1,%0; xorq %P2,%0" : "+&r"(result)
		: "r"(input->counter), "r"(other) : "cc");
	input->words[0] = result;
	return result;
}

INLINEASM_FN inlineasm_case_full_register_name(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned int result;
	asm volatile("xorl %0,%0; .ifc %V1,rax; incl %0; .endif"
		: "=&r"(result) : "a"((unsigned int)input->value) : "cc");
	input->words[0] = result;
	return input->value + result;
}

INLINEASM_SSE INLINEASM_FN inlineasm_case_aligned_frame(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long local __attribute__((aligned(32))) = input->value, observed_fp;
	asm volatile("movq %%rbp,%0; addq $3,%1"
		: "=&r"(observed_fp), "+m"(local) : : "cc");
	register unsigned long bound_fp asm("rbp");
	asm volatile("" : "=r"(bound_fp));
	inlineasm_vector value = {local, (inlineasm_native_fp ^ observed_fp) | (bound_fp ^ observed_fp)};
	inlineasm_vector other = {17, input->value ^ 0x55};
	unsigned long tag = 0;
	asm goto("paddq %1,%0; xorq %%r12,%%r12; testq $1,%2; jnz %l[odd]"
		: "+x"(value) : "x"(other), "r"(input->value) : "r12", "cc" : odd);
	goto capture;
odd:
	tag = 1UL << 30;
capture:
	__builtin_memcpy(input->words, &value, sizeof(value));
	return input->words[0] ^ input->words[1] ^ tag;
}

INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_input_goto(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0x3ff0000000000000UL | input->value << 20};
	unsigned long tag = 0;
	asm goto("ftst; testq $1,%1; jnz %l[odd]"
		: : "t"(a.value), "r"(input->value) : "cc" : odd);
	goto done;
odd:
	tag = 1UL << 30;
done:
	input->words[0] = a.bits;
	return input->value ^ tag;
}

INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_abs(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0xbff0000000000000UL | input->value << 20};
	asm volatile("fabs" : "+t"(a.value));
	input->words[0] = a.bits;
	return a.bits;
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_add(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0x3ff0000000000000UL | input->value << 20};
	inlineasm_double b = {.bits = 0x4000000000000000UL | (input->value ^ 0x55) << 20}, r;
	asm volatile("faddp" : "=t"(r.value) : "0"(a.value), "u"(b.value) : "st(1)");
	input->words[0] = r.bits;
	return r.bits ^ (r.bits >> 32);
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_generic(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0x3ff0000000000000UL | input->value << 20};
	inlineasm_double b = {.bits = 0x4000000000000000UL | (input->value ^ 0x55) << 20};
	asm volatile("fadd %1,%0" : "+&t"(a.value) : "f"(b.value));
	input->words[0] = a.bits;
	return a.bits ^ (a.bits >> 32);
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_push(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0x3ff0000000000000UL | input->value << 20}, r;
	asm volatile("fld %1" : "=&t"(r.value) : "f"(a.value));
	input->words[0] = r.bits;
	return r.bits;
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_sincos(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0x3ff0000000000000UL | input->value << 20}, c, s;
	asm volatile("fsincos" : "=t"(c.value), "=u"(s.value) : "0"(a.value));
	input->words[0] = c.bits;
	input->words[1] = s.bits;
	return c.bits ^ s.bits;
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_status(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_double a = {.bits = 0x3ff0000000000000UL | input->value << 20};
	unsigned short status;
	asm volatile("ftst; fnstsw %0" : "=a"(status) : "t"(a.value));
	input->words[0] = status;
	return status;
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_aliases(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	union { float value; unsigned int bits; } f;
	inlineasm_double d;
	asm volatile("fldpi" : "=t"(f.value), "=t"(d.value));
	input->words[0] = f.bits;
	input->words[1] = d.bits;
	return input->words[0] ^ input->words[1];
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_extended(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_extended a = {.raw = {0x8000000000000000UL | input->value, 0xbfff}};
	asm volatile("fabs" : "+t"(a.value));
	input->words[1] ^= 0x8877665544330000UL;
	__builtin_memcpy(input->words, &a.value, 10);
	return input->words[0] ^ input->words[1];
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_x87_extended_goto(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_extended a = {.raw = {0x8000000000000000UL | input->value, 0xbfff}};
	unsigned long tag = 0;
	asm goto("fabs; testq $1,%1; jnz %l[odd]" : "+t"(a.value) : "r"(input->value) : "cc" : odd);
	goto capture;
odd:
	tag = 1UL << 30;
capture:
	input->words[1] ^= 0x8877665544330000UL;
	__builtin_memcpy(input->words, &a.value, 10);
	return input->words[0] ^ input->words[1] ^ tag;
}

INLINEASM_SSE INLINEASM_FN inlineasm_case_vector_bytes(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_bytes value, add = {1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};
	__builtin_memcpy(&value, input->words, sizeof(value));
	asm volatile("paddb %1,%0" : "+x"(value) : "x"(add));
	__builtin_memcpy(input->words, &value, sizeof(value));
	return input->words[0] ^ input->words[1];
}

__attribute__((target("sse2,mmx"))) INLINEASM_FN inlineasm_case_vector_operands(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long packed = input->value, delta = input->counter;
	asm volatile("paddq %1,%0" : "+y"(packed) : "y"(delta));
	asm volatile("emms");
	register inlineasm_vector value asm("xmm3") = {input->value, input->words[1]};
	inlineasm_vector other = {0xfedcba9876543211UL, 0x1020304050607080UL};
	asm volatile("paddq %1,%0" : "+x"(value) : "x"(other) : "xmm0");
	input->words[0] = value[0] ^ packed;
	input->words[1] = value[1];
	return input->words[0] ^ input->words[1];
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_vector_early(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_words left = {input->value, 0x12345678, 0xfedcba98, input->words[1]};
	inlineasm_words right = {0xffffffff, input->value, 17, 0x87654321}, result;
	asm volatile("movdqu %1,%0; paddd %2,%0" : "=&x"(result)
		: "x"(left), "x"(right) : "xmm0");
	__builtin_memcpy(input->words, &result, sizeof(result));
	return input->words[0] ^ input->words[1];
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_vector_goto(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	inlineasm_vector value = {input->value, input->words[1]}, other = {17, 0xfedcba9876543211UL};
	unsigned long tag = 0;
	asm goto("paddq %1,%0; testq $1,%2; jnz %l[odd]"
		: "+x"(value) : "x"(other), "r"(input->value) : "cc" : odd);
	goto capture;
odd:
	tag = 1UL << 30;
capture:
	__builtin_memcpy(input->words, &value, sizeof(value));
	return input->words[0] ^ input->words[1] ^ tag;
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_float_operands(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	union { float value; unsigned int bits; } a = {.bits = 0x7fc12345U ^ input->value};
	union { float value; unsigned int bits; } b = {.bits = 0x10293847U};
	asm volatile("xorps %1,%0" : "+x"(a.value) : "x"(b.value));
	input->words[0] = a.bits;
	return a.bits;
}
INLINEASM_SSE INLINEASM_FN inlineasm_case_double_operands(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	union { double value; unsigned long bits; } a = {.bits = 0x7ff812345678abcdUL ^ input->value};
	union { double value; unsigned long bits; } b = {.bits = 0xfedcba9876543211UL};
	asm volatile("xorpd %1,%0" : "+x"(a.value) : "x"(b.value));
	input->words[1] = a.bits;
	return a.bits ^ (a.bits >> 32);
}

INLINEASM_FN inlineasm_case_vector_clobber(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long value = input->value ^ 0xfedcba9876543211UL;
	asm volatile("movq %1,%%xmm0; punpcklqdq %%xmm0,%%xmm0; "
		"paddq %%xmm0,%%xmm0; movdqu %%xmm0,%0"
		: "=m"(input->words) : "r"(value) : "xmm0");
	asm volatile("" : : : "xmm0");
	return input->words[0] ^ (input->words[1] + input->value);
}

INLINEASM_FN inlineasm_case_named_registers(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long sp = inlineasm_native_sp, fp = inlineasm_native_fp, asm_sp, asm_fp;
	unsigned int esp = inlineasm_native_esp, ebp = inlineasm_native_ebp, asm_esp, asm_ebp;
	asm volatile("movq %%rsp,%0; movq %%rbp,%1; movl %%esp,%2; movl %%ebp,%3"
		: "=r"(asm_sp), "=r"(asm_fp), "=r"(asm_esp), "=r"(asm_ebp));
	/* Write the original full-width values back; narrow writes would truncate
	 * the kernel stack address. Compare within each invocation, since native
	 * and JIT frames have different addresses and layouts.
	 */
	inlineasm_native_sp = sp;
	inlineasm_native_fp = fp;
	input->words[0] = (sp ^ asm_sp) | (fp ^ asm_fp);
	input->words[1] = (esp ^ asm_esp) | (ebp ^ asm_ebp);
	return input->value ^ input->words[0] ^ input->words[1];
}

INLINEASM_FN inlineasm_case_frame_addresses(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long frame, address, caller_frame;
	unsigned long local __attribute__((aligned(32))) = input->value;
	asm volatile("movq %%rbp,%0; movq 8(%%rbp),%1; movq (%%rbp),%2; incq %3"
		: "=&r"(frame), "=&r"(address), "=&r"(caller_frame), "+m"(local));
	/* Compare each intrinsic with its native machine observation inside the
	 * same invocation: the two oracles have different physical frames.
	 */
	/* The first chain step reads this invocation's saved frame slot. Do not
	 * dereference that saved value: arbitrary caller chains may be absent.
	 */
	input->words[0] = (frame ^ (unsigned long)__builtin_frame_address(0)) |
		(caller_frame ^ (unsigned long)__builtin_frame_address(1));
	input->words[1] = address ^ (unsigned long)__builtin_return_address(0);
	input->counter = local;
	return local ^ input->words[0] ^ input->words[1];
}

INLINEASM_FN inlineasm_case_binding(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long result;
	asm volatile("movq %1,%0; addq $3,%0; movq $1,%%r10; movq $2,%%r11; movq $3,%%r12; "
		"xorq %%rbx,%%rbx; xorq %%r13,%%r13; xorq %%r14,%%r14; xorq %%r15,%%r15"
		: "=&a"(result) : "D"(input->value)
		: "rbx", "r10", "r11", "r12", "r13", "r14", "r15", "cc");
	return result;
}
INLINEASM_FN inlineasm_case_register_map(INLINEASM_CONTEXT(context))
{
	unsigned long a, b, c, d, e, g;
	register unsigned long f asm("r8"), h asm("r13"), i asm("r14"), j asm("r15"), k asm("r9");
	asm volatile("movq $1,%0; movq $2,%1; movq $3,%2; movq $4,%3; movq $5,%4; "
		"movq $6,%5; movq $7,%6; movq $8,%7; movq $9,%8; movq $10,%9; movq $11,%10"
		: "=a"(a), "=D"(b), "=S"(c), "=d"(d), "=c"(e), "=r"(f),
		  "=b"(g), "=r"(h), "=r"(i), "=r"(j), "=r"(k));
	return a + 3*b + 5*c + 7*d + 11*e + 13*f + 17*g + 19*h + 23*i + 29*j + 31*k;
}
/* Source values remain live across an opaque result, so the allocator must
 * respect both declared native clobbers and the ordinary C call convention.
 */
#define INLINEASM_PRESSURE_INPUTS \
    unsigned long a0,a1,a2,a3,a4,a5,a6,a7,a8,a9,a10; \
    __builtin_memcpy(&a0,input->copy_source+0,8); \
    __builtin_memcpy(&a1,input->copy_source+8,8); \
    __builtin_memcpy(&a2,input->copy_source+16,8); \
    __builtin_memcpy(&a3,input->copy_source+24,8); \
    __builtin_memcpy(&a4,input->copy_source+32,8); \
    __builtin_memcpy(&a5,input->copy_source+40,8); \
    __builtin_memcpy(&a6,input->copy_source+48,8); \
    __builtin_memcpy(&a7,input->copy_source+56,8); \
    __builtin_memcpy(&a8,input->copy_source+64,8); \
    __builtin_memcpy(&a9,input->copy_source+72,8); \
    __builtin_memcpy(&a10,input->copy_source+80,8)
#define INLINEASM_PRESSURE_RESULT(t) \
    (((a0^(t))*(a1+(t))) ^ ((a2^(t))*(a3+(t))) ^ \
     ((a4^(t))*(a5+(t))) ^ ((a6^(t))*(a7+(t))) ^ \
     ((a8^(t))*(a9+(t))) ^ (a10+(t)))
INLINEASM_FN inlineasm_case_register_pressure(INLINEASM_CONTEXT(input))
{
    INLINEASM_PRESSURE_INPUTS;
    unsigned long token;
    asm volatile("xor %%r9d,%%r9d; movq %%r9,%0"
        : "=r"(token) : : "r9", "cc", "memory");
    return INLINEASM_PRESSURE_RESULT(token);
}
INLINEASM_FN inlineasm_case_register_call_pressure(INLINEASM_CONTEXT(input))
{
    INLINEASM_PRESSURE_INPUTS;
    unsigned long token = input->operation(input->value);
    return INLINEASM_PRESSURE_RESULT(token);
}
#undef INLINEASM_PRESSURE_RESULT
#undef INLINEASM_PRESSURE_INPUTS

INLINEASM_FN inlineasm_case_scratch_goto(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	register unsigned long result asm("r11") = input->value;
	asm goto("incq %0; testq $1,%0; jnz %l[odd]"
		: "+r"(result) : : "cc" : odd);
	return result ^ 0x20;
odd:
	return result ^ 0x40;
}
INLINEASM_FN inlineasm_case_flag_goto(INLINEASM_CONTEXT(context))
{
	unsigned long value = ((struct inlineasm_input *)context)->value;
	unsigned char carry;
	asm goto("btq $0,%1; jc %l[set]" : "=@ccc"(carry) : "r"(value) : "cc" : set);
	return value + carry;
set:
	return (value + carry) ^ 0x40;
}
INLINEASM_FN inlineasm_case_accumulator_choice(INLINEASM_CONTEXT(context))
{
	unsigned long value = ((struct inlineasm_input *)context)->value;
	unsigned int small = value;
	/* Scalar A operands occupy one accumulator register, not a pair. */
	asm volatile("addq $5,%0" : "+A"(value) : : "cc");
	asm volatile("addl $7,%k0" : "+A"(small) : : "cc");
	return value + small;
}
INLINEASM_FN inlineasm_case_memory_high(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long result;
	asm volatile("movq %H1,%0" : "=r"(result) : "m"(input->words));
	return result;
}
INLINEASM_FN inlineasm_case_wide_accumulator_pair(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned __int128 product;
	asm volatile("mulq %2" : "=A"(product)
		: "a"(input->value + 1), "r"(0xfedcba9876543211UL) : "cc");
	input->words[0] = product;
	input->words[1] = product >> 64;
	return input->words[0] ^ input->words[1] * 0x9e3779b9UL;
}
INLINEASM_FN inlineasm_case_wide_pair_goto(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned __int128 value = (unsigned __int128)(input->value & 1) << 64 | input->words[1];
	unsigned long tag = 0;
	asm goto("xchgq %%rax,%%rdx; testq %%rax,%%rax; jnz %l[nonzero]"
		: "+A"(value) : : "cc" : nonzero);
	goto capture;
nonzero:
	tag = 1UL << 30;
capture:
	input->words[0] = value;
	input->words[1] = value >> 64;
	return (input->words[0] + 3 * input->words[1]) ^ tag;
}
INLINEASM_FN inlineasm_case_wide_register_group(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned __int128 value = (unsigned __int128)input->words[1] << 64 | input->value;
	asm volatile("addq $7,%0" : "+r"(value) : : "cc");
	input->words[0] = value;
	input->words[1] = value >> 64;
	return input->words[0] ^ input->words[1] * 5;
}
INLINEASM_FN inlineasm_case_constraint_columns(INLINEASM_CONTEXT(context))
{
	unsigned long result, immediate, value = ((struct inlineasm_input *)context)->value;
	/* The variable needs the second column; the literal can use the first.
	 * Outputs and inputs must select the same column in each statement.
	 */
	asm volatile("movq %1,%0" : "=a,d"(result) : "I,r"(value));
	asm volatile("movq %1,%0" : "=a,d"(immediate) : "I,r"(17UL));
	asm volatile("" : "+a,d"(result));
	return (result ^ immediate) & 0x7fffffff;
}
INLINEASM_FN inlineasm_case_high_byte(INLINEASM_CONTEXT(context))
{
	unsigned long result, value = ((struct inlineasm_input *)context)->value;
	asm volatile("movzbl %h1,%k0" : "=Q"(result) : "Q"(value));
	return result;
}
INLINEASM_FN inlineasm_case_fixed_high_aliases(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	volatile unsigned char *bytes = (volatile unsigned char *)input->words;
#define FIXED_HIGH(high_name, low_name, index, increment) do { \
	register unsigned char high asm(high_name) = *(unsigned char *)context; \
	register unsigned char low asm(low_name) = increment; \
	asm volatile("addb %1,%0" : "+r"(high) : "r"(low) : "cc"); \
	bytes[index] = high; \
} while (0)
	FIXED_HIGH("ah", "al", 0, 3);
	FIXED_HIGH("bh", "bl", 1, 5);
	FIXED_HIGH("ch", "cl", 2, 7);
	FIXED_HIGH("dh", "dl", 3, 11);
#undef FIXED_HIGH
	register unsigned char high asm("ah") = *(unsigned char *)context;
	register unsigned char low asm("al") = 13;
	unsigned char odd;
	unsigned long tag = 0;
	asm volatile("addb %2,%0; testb $1,%0"
		: "+r"(high), "=@ccnz"(odd) : "r"(low) : "cc");
	bytes[4] = high;
	bytes[5] = odd;
	asm goto("addb %1,%0; testb $1,%0; jnz %l[is_odd]"
		: "+r"(high) : "r"(low) : "cc" : is_odd);
	goto capture;
is_odd:
	tag = 1UL << 30;
capture:
	bytes[6] = high;
	bytes[7] = high & 1;
	return input->words[0] ^ tag;
}
INLINEASM_FN inlineasm_case_legacy_registers(INLINEASM_CONTEXT(context))
{
	unsigned long result, value = ((struct inlineasm_input *)context)->value;
	asm volatile("movq %1,%0; addq $7,%0" : "=R"(result) : "R"(value) : "cc");
	return result & 0x7fffffff;
}
INLINEASM_FN inlineasm_case_atomic(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long delta = input->value & 7;
	asm volatile("lock xaddq %0,%1" : "+r"(delta), "+m"(input->counter) : : "memory", "cc");
	return delta ^ input->counter;
}
INLINEASM_FN inlineasm_case_barrier(INLINEASM_CONTEXT(context))
{
	asm volatile("mfence" : : : "memory");
	return ((struct inlineasm_input *)context)->value;
}
INLINEASM_FN inlineasm_case_readonly_literal(INLINEASM_CONTEXT(context))
{
	INLINEASM_CONTEXT(input) = context;
	unsigned long result;
	/* RIP-relative identity and an ordinary bounded source index. The BPF
	 * backend's native record owns this unnamed-address string allocation.
	 */
	asm volatile("leaq %c1(%%rip),%0; movzbl (%0,%2),%k0" : "=&r"(result)
		: "i"("native literal!!"), "r"(input->value & 15) : "memory");
	return result;
}
INLINEASM_FN inlineasm_case_irq(INLINEASM_CONTEXT(context))
{
	unsigned long flags;
	asm volatile("pushfq; popq %0; cli; pushq %0; popfq" : "=&r"(flags) : : "memory", "cc");
	return (flags >> 9) & 1;
}
INLINEASM_FN inlineasm_case_cpuid(INLINEASM_CONTEXT(context))
{
	unsigned int a, b, c, d;
	asm volatile("cpuid" : "=a"(a), "=b"(b), "=c"(c), "=d"(d) : "0"(0), "2"(0) : "cc");
	return (a ^ b ^ c ^ d) & 0x7fffffffU;
}
INLINEASM_FN inlineasm_case_msr(INLINEASM_CONTEXT(context))
{
	unsigned int low, high;
	asm volatile("rdmsr" : "=a"(low), "=d"(high) : "c"(0xc0000080U));
	return low ^ high;
}
INLINEASM_FN inlineasm_case_static_key(INLINEASM_CONTEXT(context))
{
	asm goto("1: .byte 0x0f,0x1f,0x44,0,0\n"
		 ".pushsection __jump_table,\"aw\"\n.balign 8\n"
		 ".long 1b-.,%l[enabled]-.\n.quad %c0-.\n.popsection\n"
		 : : "i"(&inlineasm_codegen_key) : : enabled);
	return 11;
enabled:
	return 22;
}
INLINEASM_FN inlineasm_case_alternative(INLINEASM_CONTEXT(context))
{
	unsigned long result;
	asm volatile("1: movl $1,%%eax\n2:\n"
		 ".pushsection .altinstr_replacement,\"ax\"\n3: movl $2,%%eax\n4:\n.popsection\n"
		 ".pushsection .altinstructions,\"a\"\n.long 1b-.,3b-.\n.long 117\n"
		 ".byte 2b-1b,4b-3b\n.popsection\n" : "=a"(result));
	return result;
}
INLINEASM_FN inlineasm_case_sections(INLINEASM_CONTEXT(context))
{
	unsigned long result, value = ((struct inlineasm_input *)context)->value;
	asm volatile(".pushsection .inlineasm.state,\"aw\",@nobits\n.balign 64\n"
		 ".globl inlineasm_fixture_state\ninlineasm_fixture_state: .zero 8\n.popsection\n"
		 ".pushsection .inlineasm.opaque,\"a\"\n.long inlineasm_codegen_key-.\n.popsection\n"
		 : : : "memory");
	asm volatile("jmp 3f\n2:\n.pushsection .text.inlineasm.helper,\"ax\"\n.balign 16\n"
		 "3: mov inlineasm_fixture_state(%%rip),%%rax\ninc %%rax\n"
		 "mov %%rax,inlineasm_fixture_state(%%rip)\nadd %%rdi,%%rax\njmp 2b\n.popsection\n"
		 : "=a"(result) : "D"(value) : "memory", "cc");
	return result;
}
INLINEASM_FN inlineasm_case_exception(INLINEASM_CONTEXT(context))
{
	unsigned long result, address = ((struct inlineasm_input *)context)->words[0];
	asm volatile("1: movq (%1),%0\n2:\n.pushsection .fixup,\"ax\"\n"
		 "3: movq $-14,%0\njmp 2b\n.popsection\n.pushsection __ex_table,\"a\"\n"
		 ".balign 4\n.long 1b-.,3b-.,1\n.popsection\n"
		 : "=r"(result) : "r"(address) : "memory");
	return result & 0xffffffffUL;
}
#endif
