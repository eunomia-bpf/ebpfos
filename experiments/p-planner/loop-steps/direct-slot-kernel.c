// SPDX-License-Identifier: GPL-2.0-only
/* Private diagnostic: public L1 direct entry, no native site redirection. */
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_entry.h>
#include <linux/ebpfos_irq_route.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/uaccess.h>
#include "direct-slot.h"

__bpf_kfunc_start_defs();
__bpf_kfunc u64 bpf_p_step_child(u64 seed)
{
	struct ebpfos_component_irq_frame context = {};
	struct ebpfos_executor_root_slot *slot;
	u32 result = 0;
	int error;

	context.args[0] = 65;
	context.args[1] = seed;
	slot = ebpfos_executor_root_lookup(P_STEP_CHILD);
	error = ebpfos_component_call_slot(slot, P_STEP_ROLE, &context, &result);
	return ((u64)(u32)-error << 32) | result;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(p_step_child_ids)
BTF_ID_FLAGS(func, bpf_p_step_child)
BTF_KFUNCS_END(p_step_child_ids)
static const struct btf_kfunc_id_set p_step_child_set = {
	.owner = THIS_MODULE, .set = &p_step_child_ids,
};

static long p_step_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	struct ebpfos_component_irq_frame context = {};
	struct ebpfos_executor_root_slot *slot;
	struct p_step_call call;

	if (cmd != P_STEP_CALL)
		return -ENOTTY;
	if (copy_from_user(&call, (void __user *)arg, sizeof(call)))
		return -EFAULT;
	context.args[0] = call.iterations;
	context.args[1] = call.seed;
	slot = ebpfos_executor_root_lookup(P_STEP_OBJECT);
	/* Exercise L1's own CPU pinning; this caller does not disable preemption. */
	call.error = ebpfos_component_call_slot(slot, P_STEP_ROLE, &context, &call.result);
	return copy_to_user((void __user *)arg, &call, sizeof(call)) ? -EFAULT : 0;
}
static const struct file_operations p_step_fops = {
	.owner = THIS_MODULE, .unlocked_ioctl = p_step_ioctl,
};
static struct miscdevice p_step_device = {
	.minor = MISC_DYNAMIC_MINOR, .name = "p-direct-step", .fops = &p_step_fops,
};
static int __init p_step_init(void)
{
	int error = register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT,
					    &p_step_child_set);
	return error ? error : misc_register(&p_step_device);
}
late_initcall(p_step_init);
