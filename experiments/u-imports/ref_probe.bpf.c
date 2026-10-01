// SPDX-License-Identifier: GPL-2.0
/* Generated get/put wrapper verifier probe. Loaded, never attached. */
#define SEC(name) __attribute__((section(name), used))
#ifndef __ksym
#define __ksym __attribute__((section(".ksyms")))
#endif
struct file;

extern struct file *bpf_ebpfos_import_fget(unsigned int fd) __ksym;
extern void bpf_ebpfos_import_fput(struct file *file) __ksym;

SEC("syscall") int u_ref_probe(void *ctx)
{
	struct file *file = bpf_ebpfos_import_fget(0);
	(void)ctx;
#ifndef U_LEAK
	if (file)
		bpf_ebpfos_import_fput(file);
#endif
	return 0;
}

char u_ref_license[] SEC("license") = "GPL";
