// SPDX-License-Identifier: GPL-2.0-only
/* Private timer for public L1 entry; never patches a native function. */
#include <linux/ebpfos.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/filter.h>
#include <linux/ebpfos_entry.h>
/* Frozen f41fba479 implementation, renamed by the normal C compiler. */
int s_slot_original_call(struct ebpfos_executor_root_slot *, u64,
                         const void *, u32 *);
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/ktime.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/preempt.h>
#include <linux/uaccess.h>
#include "slot-bench.h"
#include "slot-body.h"

static atomic_t hold_state = ATOMIC_INIT(0);
static struct ebpfos_executor_root_slot *import_slot;
static atomic64_t import_errors = ATOMIC64_INIT(0);

__bpf_kfunc_start_defs();
__bpf_kfunc void bpf_s_slot_hold(void)
{
    u64 end = ktime_get_ns() + 200000000;

    atomic_set_release(&hold_state, 1);
    while (ktime_get_ns() < end)
        cpu_relax();
    atomic_set_release(&hold_state, 2);
}
/* A typed scalar measurement bridge. The parent is invoked through L1 and
 * keeps RCU across this nested call. No program address is cached here.
 */
__bpf_kfunc u64 bpf_s_slot_import(u64 seed)
{
    struct ebpfos_component_irq_frame frame = {};
    u32 result = 0;
    int error;

    frame.args[0] = seed;
    error = ebpfos_component_call_slot_rcu(READ_ONCE(import_slot), S_SLOT_ROLE,
                                          &frame, &result);
    if (error)
        atomic64_inc(&import_errors);
    return ((u64)(u32)-error << 32) | result;
}
__bpf_kfunc_end_defs();
BTF_KFUNCS_START(slot_hold_ids)
BTF_ID_FLAGS(func, bpf_s_slot_hold)
BTF_ID_FLAGS(func, bpf_s_slot_import)
BTF_KFUNCS_END(slot_hold_ids)
static const struct btf_kfunc_id_set slot_hold_set = {
    .owner = THIS_MODULE, .set = &slot_hold_ids,
};

static long slot_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct ebpfos_executor_root_slot *slot;
    struct s_slot_sample sample;
    struct ebpfos_component_irq_frame frame = {};
    u64 epoch, start;
    u32 result = 0;
    unsigned i;
    int error = 0;

    if (cmd == S_SLOT_HOLD_STATE) {
        result = atomic_read_acquire(&hold_state);
        return copy_to_user((void __user *)arg, &result, sizeof(result)) ? -EFAULT : 0;
    }
    if (cmd == S_SLOT_QUIESCE) {
        if (copy_from_user(&epoch, (void __user *)arg, sizeof(epoch)))
            return -EFAULT;
        return ebpfos_executor_root_quiesce(S_SLOT_OBJECT, epoch);
    }
    if (cmd == S_SLOT_RESUME) {
        ebpfos_executor_root_resume(S_SLOT_OBJECT);
        return 0;
    }
    if (cmd != S_SLOT_SAMPLE && cmd != S_SLOT_HOLD)
        return -ENOTTY;
    if (copy_from_user(&sample, (void __user *)arg, sizeof(sample)))
        return -EFAULT;
    if (!sample.calls || sample.calls > 4096 || sample.mode > 4)
        return -EINVAL;
    if (cmd == S_SLOT_HOLD)
        atomic_set(&hold_state, 0);
    slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT);
    if (sample.mode == 4) {
        WRITE_ONCE(import_slot, slot);
        atomic64_set(&import_errors, 0);
        slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 1);
    }
    frame.args[0] = sample.seed;
    sample.checksum = 0;
    preempt_disable();
    if (sample.mode == 3)
        rcu_read_lock();
    start = ktime_get_ns();
    for (i = 0; i < sample.calls; i++) {
        if (sample.mode == 0)
            result = s_slot_mix(sample.seed);
        else if (sample.mode == 1)
            error = s_slot_original_call(slot, S_SLOT_ROLE, &frame, &result);
        else if (sample.mode == 3)
            error = ebpfos_component_call_slot_rcu(slot, S_SLOT_ROLE, &frame, &result);
        else
            error = ebpfos_component_call_slot(slot, S_SLOT_ROLE, &frame, &result);
        if (error)
            break;
        sample.checksum += result;
    }
    sample.ns = ktime_get_ns() - start;
    if (sample.mode == 3)
        rcu_read_unlock();
    preempt_enable();
    if (sample.mode == 4 && atomic64_read(&import_errors))
        error = -EIO;
    sample.error = error;
    sample.result = result;
    return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
}
static const struct file_operations slot_fops = {
    .owner = THIS_MODULE, .unlocked_ioctl = slot_ioctl,
};
static struct miscdevice slot_device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "s-direct-slot", .fops = &slot_fops,
};
static int __init slot_init(void)
{
    int error = register_btf_kfunc_id_set(BPF_PROG_TYPE_RAW_TRACEPOINT, &slot_hold_set);
    return error ? error : misc_register(&slot_device);
}
late_initcall(slot_init);
