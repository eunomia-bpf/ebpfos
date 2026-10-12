// SPDX-License-Identifier: GPL-2.0-only
/* One scalar instruction-family control, not a Linux-source admission claim.
 * Both function declarations/bodies come from the configured original source.
 * The oracle uses BPF solely to call the existing native Linux read service.
 */
#ifdef EBPFOS_ORACLE_SOURCE
#include EBPFOS_ORACLE_SOURCE
#else
#include <asm/special_insns.h>
#ifdef EBPFOS_FLAGS_CONTROL
#include <asm/irqflags.h>
#endif
#endif
#ifdef EBPFOS_MSR_CONTROL
#include <asm/msr.h>
#endif

#ifndef EBPFOS_NATIVE_SCALAR_READER
#define EBPFOS_NATIVE_SCALAR_READER native_read_cr4
#endif
#ifndef EBPFOS_ORACLE_SCALAR_READER
#define EBPFOS_ORACLE_SCALAR_READER bpf_ebpfos_x86_read_cr4
#endif

#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
#if defined(EBPFOS_MSR_SHORT_OUTPUT)
unsigned int msr_short_output SEC(".bss.msr_short");
#elif defined(EBPFOS_MSR_READONLY_OUTPUT)
const u64 msr_readonly_output SEC(".rodata.msr_output") = 0;
#endif

SEC("syscall") __no_profile int write_closure_driver(const struct request *request)
{
	unsigned long seed = request->seed & 511;
#ifdef EBPFOS_MSR_CONTROL
	unsigned int index = request->function & 1 ? 0xffffffffU : MSR_EFER;
	struct { u64 before, value, after; } output = {
		.before = 0x13579bdf2468ace0UL ^ seed,
		.value = ~seed,
		.after = 0xfedcba9876543210UL ^ seed,
	};
#ifdef EBPFOS_ORACLE_SOURCE
	unsigned int status = 0x12345678U;
#ifdef EBPFOS_MSR_BOTH
	if (seed & 256) {
		output.value = bpf_ebpfos_x86_rdmsr_unchecked(index, &status);
		closure_answer.result = 0; /* __rdmsr has no error-status result. */
	} else
#endif
	{
	output.value = bpf_ebpfos_x86_rdmsr(index, &status);
	closure_answer.result = (int)status;
	}
#else
#ifdef EBPFOS_MSR_BOTH
	if (seed & 256) {
		output.value = __rdmsr(index);
		closure_answer.result = 0;
	} else
#endif
	{
#if defined(EBPFOS_MSR_NULL_OUTPUT)
	closure_answer.result = native_read_msr_safe(index, (u64 *)0);
#elif defined(EBPFOS_MSR_SHORT_OUTPUT)
	closure_answer.result = native_read_msr_safe(index, (u64 *)&msr_short_output);
#elif defined(EBPFOS_MSR_READONLY_OUTPUT)
	closure_answer.result = native_read_msr_safe(index, (u64 *)&msr_readonly_output);
#else
	closure_answer.result = native_read_msr_safe(index, &output.value);
#endif
	}
#endif
	closure_answer.untouched = request->function ^ 0xa5a5a5a5U;
	closure_answer.values[0] = output.value;
	closure_answer.values[1] = index;
	closure_answer.values[2] = output.before;
	closure_answer.values[3] = output.after;
#else
#ifdef EBPFOS_ORACLE_SOURCE
	unsigned long value = EBPFOS_ORACLE_SCALAR_READER();
#else
	unsigned long value = EBPFOS_NATIVE_SCALAR_READER();
#endif
	closure_answer.result = 0;
	closure_answer.untouched = request->function ^ 0xa5a5a5a5U;
	closure_answer.values[0] = value;
#ifdef EBPFOS_FLAGS_CONTROL
	/* Linux's save_fl interface specifies IF; other returned bits are undefined.
	 * Keep the complete snapshot in word zero while comparing only that contract.
	 */
	value &= X86_EFLAGS_IF;
	closure_answer.values[1] = value;
	closure_answer.values[2] = ~value;
	closure_answer.values[3] = value ^ seed;
#else
	closure_answer.values[1] = ~value;
	closure_answer.values[2] = (value >> (seed & 63)) ^ (seed << 32);
	closure_answer.values[3] = value + seed;
#endif
#endif
	return 0;
}

char closure_license[] SEC("license") = "GPL";
