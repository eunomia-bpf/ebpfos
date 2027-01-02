// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Native differential controls for the C6 JIT test. */
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/fs.h>
#include <linux/jump_label.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include <linux/vmalloc.h>
#include <asm/alternative.h>
#include <asm/cpufeatures.h>
#include <asm/irqflags.h>

DEFINE_STATIC_KEY_FALSE(asmjit_test_key);
EXPORT_SYMBOL_GPL(asmjit_test_key);
unsigned long asmjit_test_fault_address;
EXPORT_SYMBOL_GPL(asmjit_test_fault_address);
static void *fault_area;

struct asmjit_request {
	u32 fd, pattern, enabled, reserved;
	u64 input, native, actual, before, after, scratch;
};

static noinline unsigned long native_control(u32 pattern, unsigned long input)
{
	unsigned long value, flags;

	switch (pattern) {
	case 0:
		return static_branch_unlikely(&asmjit_test_key) ? 22 : 11;
	case 1:
		asm volatile(ALTERNATIVE("mov $1, %0", "mov $2, %0", X86_FEATURE_ALWAYS)
			     : "=a"(value));
		return value;
	case 2:
		asm volatile("mfence" : : : "memory");
		return input * 3 + 7;
	case 3:
		raw_local_irq_save(flags);
		value = native_save_fl() & X86_EFLAGS_IF;
		raw_local_irq_restore(flags);
		return value;
	case 4:
		asm volatile("1: mov (%1), %0\n"
			     "2:\n"
			     ".pushsection .fixup,\"ax\"\n"
			     "3: mov $-14, %0\n"
			     "jmp 2b\n"
			     ".popsection\n"
			     ".pushsection __ex_table,\"a\"\n"
			     ".balign 4\n"
			     ".long 1b-.,3b-.,1\n"
			     ".popsection\n"
			     : "=r"(value) : "r"(input) : "memory");
		return value;
	case 5:
		asm volatile("mfence\n"
			     ".pushsection .asmjit.state,\"aw\",@nobits\n"
			     ".balign 64\n"
			     ".globl asmjit_native_state\n"
			     "asmjit_native_state: .zero 8\n"
			     ".popsection\n"
			     ".pushsection .asmjit.opaque,\"a\"\n"
			     ".long asmjit_test_key-.\n"
			     ".popsection\n" : : : "memory");
		asm volatile("jmp 3f\n"
			     "2:\n"
			     ".pushsection .text.asmjit.helper,\"ax\"\n"
			     ".balign 16\n"
			     "3: mov asmjit_native_state(%%rip),%%rax\n"
			     "inc %%rax\n"
			     "mov %%rax,asmjit_native_state(%%rip)\n"
			     "add %%rdi,%%rax\n"
			     "jmp 2b\n"
			     ".popsection\n" : "=a"(value) : "D"(input) : "memory", "cc");
		return value;
	default:
		return -EINVAL;
	}
}

unsigned long asmjit_native_expected(u32 pattern, unsigned long input);
unsigned long asmjit_native_expected(u32 pattern, unsigned long input)
{
	return native_control(pattern, input);
}
EXPORT_SYMBOL_GPL(asmjit_native_expected);

static long asmjit_ioctl(struct file *file, unsigned int command, unsigned long arg)
{
	struct asmjit_request request;
	struct bpf_prog *prog;
	register unsigned long scratch asm("r12") = 0x123456789abcdef0UL;
	extern unsigned long asmjit_native_state;

	if (command == 1) {
		WRITE_ONCE(asmjit_native_state, 0);
		return 0;
	}
	if (copy_from_user(&request, (void __user *)arg, sizeof(request)))
		return -EFAULT;
	prog = bpf_prog_get_type(request.fd, BPF_PROG_TYPE_RAW_TRACEPOINT);
	if (IS_ERR(prog))
		return PTR_ERR(prog);
	if (request.enabled)
		static_branch_enable(&asmjit_test_key);
	else
		static_branch_disable(&asmjit_test_key);
	if (request.pattern == 4)
		request.input = asmjit_test_fault_address;
	request.native = native_control(request.pattern, request.input);
	request.before = native_save_fl();
	asm volatile("" : "+r"(scratch));
	request.actual = bpf_prog_run(prog, (void *)(unsigned long)request.input);
	asm volatile("" : "+r"(scratch));
	request.scratch = scratch;
	request.after = native_save_fl();
	bpf_prog_put(prog);
	return copy_to_user((void __user *)arg, &request, sizeof(request)) ? -EFAULT : 0;
}

static const struct file_operations asmjit_fops = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = asmjit_ioctl,
};

static struct miscdevice asmjit_device = {
	.minor = MISC_DYNAMIC_MINOR,
	.name = "asmjit",
	.fops = &asmjit_fops,
	.mode = 0600,
};

static int __init asmjit_init(void)
{
	int err;

	fault_area = vmalloc(PAGE_SIZE);
	if (!fault_area)
		return -ENOMEM;
	/* vmalloc reserves an unmapped guard page after the allocation. */
	asmjit_test_fault_address = (unsigned long)fault_area + PAGE_SIZE;
	err = misc_register(&asmjit_device);
	if (err)
		vfree(fault_area);
	return err;
}

static void __exit asmjit_exit(void)
{
	misc_deregister(&asmjit_device);
	vfree(fault_area);
}

module_init(asmjit_init);
module_exit(asmjit_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native controls for trusted BPF inline assembly");
