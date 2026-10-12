// SPDX-License-Identifier: GPL-2.0-only
/* One scalar instruction-family control, not a Linux-source admission claim.
 * Both function declarations/bodies come from the configured original source.
 * The oracle uses BPF solely to call the existing native Linux read service.
 */
#ifdef EBPFOS_ORACLE_SOURCE
#include EBPFOS_ORACLE_SOURCE
#else
#include <asm/special_insns.h>
#endif

#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; };
struct answer { int result; unsigned int untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");

SEC("syscall") __no_profile int write_closure_driver(const struct request *request)
{
	unsigned long seed = request->seed & 511;
#ifdef EBPFOS_ORACLE_SOURCE
	unsigned long value = bpf_ebpfos_x86_read_cr4();
#else
	unsigned long value = native_read_cr4();
#endif
	closure_answer.result = 0;
	closure_answer.untouched = request->function ^ 0xa5a5a5a5U;
	closure_answer.values[0] = value;
	closure_answer.values[1] = ~value;
	closure_answer.values[2] = (value >> (seed & 63)) ^ (seed << 32);
	closure_answer.values[3] = value + seed;
	return 0;
}

char closure_license[] SEC("license") = "GPL";
