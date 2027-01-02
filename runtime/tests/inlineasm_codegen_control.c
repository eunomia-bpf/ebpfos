// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/jump_label.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/vmalloc.h>
#include <linux/objtool.h>
#include <asm/fpu/api.h>
#include "fixtures/inlineasm_cases.h"

/* The source control deliberately writes SP and BP back through register
 * variables. Objtool cannot follow that saved-value equality.
 */
STACK_FRAME_NON_STANDARD(inlineasm_case_named_registers);

#ifndef INLINEASM_AOT
DEFINE_STATIC_KEY_FALSE(inlineasm_codegen_key);
EXPORT_SYMBOL_GPL(inlineasm_codegen_key);
#endif
struct inlineasm_request {
	char name[64];
	u32 fd, enabled, native_abi;
	u64 input, native, actual, memory_match, registers_match, irq_match;
};
struct inlineasm_case { const char *name; unsigned long (*function)(struct inlineasm_input *); };
#define CASE(name) { #name, inlineasm_case_##name },
static const struct inlineasm_case cases[] = { INLINEASM_CASE_LIST(CASE) };
#ifdef INLINEASM_AOT
extern const struct inlineasm_case *inlineasm_codegen_native_cases;
#else
const struct inlineasm_case *inlineasm_codegen_native_cases = cases;
EXPORT_SYMBOL_GPL(inlineasm_codegen_native_cases);
#endif
static void *fault_area;
#undef CASE
static __attribute__((__noinline__, __no_instrument_function__))
unsigned long inlineasm_native_operation(unsigned long value)
{
	asm volatile("movabsq $0xd3c6a9f0275be184,%%r9" : : : "r9");
	return (value + 7) ^ 0x55;
}

static long check(struct file *file, unsigned int command, unsigned long argument)
{
	struct inlineasm_request request;
	struct inlineasm_input native, compiled;
#ifndef INLINEASM_AOT
	struct bpf_prog *program;
#endif
	unsigned long before, after;
	unsigned short native_stack, compiled_stack;
	register unsigned long rb asm("rbx") = 0x1111222233334444UL;
	register unsigned long r12 asm("r12") = 0x123456789abcdef0UL;
	register unsigned long r13 asm("r13") = 0x2222333344445555UL;
	register unsigned long r14 asm("r14") = 0x3333444455556666UL;
	register unsigned long r15 asm("r15") = 0x4444555566667777UL;
	unsigned int index;
	void *probe_address;
	if (copy_from_user(&request, (void __user *)argument, sizeof(request))) return -EFAULT;
	request.name[sizeof(request.name)-1] = 0;
	/* Command1 tests the existing JIT probe-destination exception mapping.
	 * The normal source-definition path continues to use command0.
	 */
	if (command > 1 || (command && request.native_abi > 6)) return -EINVAL;
#ifdef INLINEASM_AOT
	if (command) return -EINVAL;
#endif
	for (index = 0; index < ARRAY_SIZE(cases); index++)
		if (!strcmp(request.name, cases[index].name)) break;
	if (!command && index == ARRAY_SIZE(cases)) return -ENOENT;
#ifndef INLINEASM_AOT
	program = bpf_prog_get_type(request.fd, command || request.native_abi ?
		BPF_PROG_TYPE_TRACING : BPF_PROG_TYPE_RAW_TRACEPOINT);
	if (IS_ERR(program)) return PTR_ERR(program);
	if (command && (!program->jited || !program->aux->native_frame ||
		program->aux->num_exentries != 1 || program->len < 5 ||
		BPF_CLASS(program->insnsi[2].code) != BPF_LDX ||
		BPF_MODE(program->insnsi[2].code) !=
			(request.native_abi < 4 ? BPF_PROBE_MEM : BPF_PROBE_MEMSX) ||
		program->insnsi[2].dst_reg != BPF_REG_ARG6)) {
		bpf_prog_put(program);
		return -EPROTO;
	}
#endif
	if (request.enabled) static_branch_enable(&inlineasm_codegen_key);
	else static_branch_disable(&inlineasm_codegen_key);
	native = (struct inlineasm_input){request.input,
		{(unsigned long)fault_area + PAGE_SIZE, request.input ^ 0x55}, 7,
		inlineasm_native_operation};
	/* A shared, initialized eight-byte prefix ends at vmalloc's guard page.
	 * The transfer fixture can finish that prefix and then recover a fault.
	 */
	*(u64 *)((char *)fault_area + PAGE_SIZE - 8) = request.input ^ 0x55;
	for (unsigned int byte = 0; byte < sizeof(native.copy_source); byte++)
		native.copy_source[byte] = (request.input >> (8 * (byte % 8))) + 37 * byte + 11;
	compiled = native;
	probe_address = (char *)fault_area + PAGE_SIZE - (request.enabled ? 0 : 8);
	migrate_disable();
	/* Test context for the original source's vector operations, shared by
	 * the native oracle and JIT invocation. This is not a program adapter.
	 */
	kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR);
	if (command) {
		static const unsigned char widths[] = {1,2,4,8,1,2,4};
		unsigned long value = 0;
		if (copy_from_kernel_nofault(&value, probe_address, widths[request.native_abi]))
			value = 0;
		if (request.native_abi == 4) value = (long)(signed char)value;
		if (request.native_abi == 5) value = (long)(short)value;
		if (request.native_abi == 6) value = (long)(int)value;
		request.native = value;
	} else
		request.native = inlineasm_codegen_native_cases[index].function(&native);
#ifndef INLINEASM_AOT
	/* The raw-tracepoint runner's public result is 32 bits. AOT uses the
	 * source unsigned-long return directly and compares its complete value.
	 */
	if (!command && program->type == BPF_PROG_TYPE_RAW_TRACEPOINT)
		request.native = (u32)request.native;
#endif
	asm volatile("fnstsw %0" : "=a"(native_stack) : : "memory");
	/* Give each oracle the same initialized x87/MXCSR context. An asm-goto
	 * edge can leave caller-clobbered x87 state behind.
	 */
	kernel_fpu_end();
	kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR);
	asm volatile("pushfq; popq %0" : "=r"(before));
	asm volatile("" : "+r"(rb), "+r"(r12), "+r"(r13), "+r"(r14), "+r"(r15));
#ifdef INLINEASM_AOT
	request.actual = cases[index].function(&compiled);
#else
	if (command)
		request.actual = ((unsigned long (*)(const void *))program->bpf_func)(&probe_address);
	else if (program->type == BPF_PROG_TYPE_TRACING)
		request.actual = ((unsigned long (*)(struct inlineasm_input *))program->bpf_func)(&compiled);
	else
		request.actual = bpf_prog_run(program, &compiled);
#endif
	asm volatile("fnstsw %0" : "=a"(compiled_stack) : : "memory");
	asm volatile("" : "+r"(rb), "+r"(r12), "+r"(r13), "+r"(r14), "+r"(r15));
	asm volatile("pushfq; popq %0" : "=r"(after));
	kernel_fpu_end();
	request.registers_match = rb == 0x1111222233334444UL && r12 == 0x123456789abcdef0UL &&
		r13 == 0x2222333344445555UL && r14 == 0x3333444455556666UL && r15 == 0x4444555566667777UL &&
		!((native_stack ^ compiled_stack) & 0x3800);
	request.irq_match = !((before ^ after) & 512);
	migrate_enable();
	request.memory_match = !memcmp(&native, &compiled, sizeof(native));
#ifndef INLINEASM_AOT
	bpf_prog_put(program);
#endif
	return copy_to_user((void __user *)argument, &request, sizeof(request)) ? -EFAULT : 0;
}
static const struct file_operations operations = {.owner=THIS_MODULE, .unlocked_ioctl=check};
#ifdef INLINEASM_AOT
#define INLINEASM_DEVICE "inlineasm_codegen_aot"
#else
#define INLINEASM_DEVICE "inlineasm_codegen"
#endif
static struct miscdevice device = {.minor=MISC_DYNAMIC_MINOR, .name=INLINEASM_DEVICE, .fops=&operations};
static int __init start(void)
{
	int error;
	fault_area = vmalloc(PAGE_SIZE);
	if (!fault_area) return -ENOMEM;
	error = misc_register(&device);
	if (error) vfree(fault_area);
	return error;
}
static void __exit stop(void)
{
	static_branch_disable(&inlineasm_codegen_key);
	misc_deregister(&device);
	vfree(fault_area);
}
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("LLVM inline assembly differential test");
