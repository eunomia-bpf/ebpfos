// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Fixture for a private native body whose unused first C formal is removed.
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/module.h>
static noinline unsigned long retention_unused(unsigned long unused, unsigned long value)
{
	asm volatile("" : : "r" (value) : "memory");
	return value * 17 + 3;
}
__bpf_kfunc_start_defs();
__bpf_kfunc unsigned long retention_oracle(unsigned long a, unsigned long b)
{
	return retention_unused(a, b);
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(retention_ids)
BTF_ID_FLAGS(func, retention_unused)
BTF_ID_FLAGS(func, retention_oracle)
BTF_KFUNCS_END(retention_ids)
static const struct btf_kfunc_id_set retention_set = {
	.owner = THIS_MODULE, .set = &retention_ids,
};
static int __init retention_init(void)
{
	return register_btf_kfunc_id_set(BPF_PROG_TYPE_SYSCALL, &retention_set);
}
static void __exit retention_exit(void) {}
module_init(retention_init);
module_exit(retention_exit);
MODULE_LICENSE("GPL");
