// SPDX-License-Identifier: GPL-2.0-only
/* Generic negative fixture: supply no result, or a result with no staged
 * words. It intentionally does not implement a native function. */
#define SEC(name) __attribute__((section(name), used))
typedef unsigned long long u64;
struct frame { u64 args[12]; };
extern void bpf_ebpfos_function_output(u64 token, u64 value)
	__attribute__((section(".ksyms")));
SEC("raw_tracepoint/scope_incomplete")
int probe(const struct frame *ctx)
{
#if OUTPUT_PRESENT
	bpf_ebpfos_function_output(ctx->args[11], 0);
#endif
	return 0;
}
char LICENSE[] SEC("license") = "GPL";
