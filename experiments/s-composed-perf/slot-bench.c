// SPDX-License-Identifier: GPL-2.0-only
/* Private timer for public L1 entry; never patches a native function. */
#include <linux/ebpfos.h>
#include <linux/btf.h>
#include <linux/btf_ids.h>
#include <linux/filter.h>
#include <linux/ebpfos_entry.h>
/* Frozen 71f4446a9 implementation, renamed by the normal C compiler. */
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
#include "executor_root.h"
#include "step_scope.h"

static atomic_t hold_state = ATOMIC_INIT(0);
static struct ebpfos_executor_root_slot *import_slot;
static atomic64_t import_errors = ATOMIC64_INIT(0);

int bpf_ebpfos_function_step_read(void *dst, u32 dst__sz, struct bpf_prog_aux *aux);
void bpf_ebpfos_function_step_save(const void *src, u32 src__sz, struct bpf_prog_aux *aux);

__bpf_kfunc_start_defs();
/* Opaque native wrappers exercise transitive use of the step service. */
__bpf_kfunc int bpf_s_slot_step_read(void *dst, u32 dst__sz, struct bpf_prog_aux *aux)
{
    return bpf_ebpfos_function_step_read(dst, dst__sz, aux);
}
__bpf_kfunc void bpf_s_slot_step_save(const void *src, u32 src__sz, struct bpf_prog_aux *aux)
{
    bpf_ebpfos_function_step_save(src, src__sz, aux);
}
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
BTF_ID_FLAGS(func, bpf_s_slot_step_read)
BTF_ID_FLAGS(func, bpf_s_slot_step_save)
BTF_KFUNCS_END(slot_hold_ids)
static const struct btf_kfunc_id_set slot_hold_set = {
    .owner = THIS_MODULE, .set = &slot_hold_ids,
};

/* Measure whole pairs in batches: do not put clock reads in each stage of a
 * production call. RCU and a publication-stable binding cover this diagnostic
 * batch; the JIT-only row also keeps the normal stock callbacks around it.
 */
static int slot_stage(struct ebpfos_executor_root_slot *slot,
                      struct s_slot_sample *sample)
{
    struct ebpfos_executor_root_bundle *bundle;
    struct ebpfos_executor_root_role *target;
    struct ebpfos_binding *binding;
    struct ebpfos_executor_root_lease lease = {};
    struct ebpfos_executor_root_role_snapshot snapshot = {};
    struct bpf_tramp_run_ctx run_ctx = {};
    struct ebpfos_step_scope step;
    struct ebpfos_component_irq_frame frame = {};
    u64 start, entered = 0;
    u32 result = 0;
    int error = 0;

    if (!slot || sample->mode > S_SLOT_STAGE_CALLBACKS_DIRECT)
        return -EINVAL;
    frame.args[0] = sample->seed;
    sample->checksum = 0;
    preempt_disable();
    rcu_read_lock();
    bundle = rcu_dereference(slot->active);
    if (!bundle || bundle->role_count != 1 || !bundle->roles[0].entry) {
        error = -ENOENT;
        goto out;
    }
    target = &bundle->roles[0];
    binding = target->binding;
    if (sample->mode == S_SLOT_STAGE_JIT) {
        entered = binding->prog_enter(binding->prog, &run_ctx);
        if (!entered) {
            binding->prog_exit(binding->prog, 0, &run_ctx);
            error = -EBUSY;
            goto out;
        }
    }
    start = ktime_get_ns();
    for (unsigned i = 0; i < sample->calls; i++) {
        switch (sample->mode) {
        case S_SLOT_STAGE_GATE:
            error = ebpfos_executor_root_lease_try_begin_slot_rcu(
                slot, S_SLOT_ROLE, &lease, &snapshot);
            if (!error) ebpfos_executor_root_lease_end(&lease);
            result = snapshot.prog_id;
            break;
        case S_SLOT_STAGE_CALLBACKS: {
            u64 token = binding->prog_enter(binding->prog, &run_ctx);
            binding->prog_exit(binding->prog, token, &run_ctx);
            if (!token) error = -EBUSY;
            result = !!token;
            break;
        }
        case S_SLOT_STAGE_CALLBACKS_DIRECT: {
            u64 token = __bpf_prog_enter_recur(binding->prog, &run_ctx);
            __bpf_prog_exit_recur(binding->prog, token, &run_ctx);
            if (!token) error = -EBUSY;
            result = !!token;
            break;
        }
        case S_SLOT_STAGE_ACCOUNTING:
            error = ebpfos_binding_invocation_enter(binding);
            if (!error) atomic64_dec_return(&binding->invocation_state);
            result = !error;
            break;
        case S_SLOT_STAGE_STEPS:
            ebpfos_step_enter(&step, binding->prog->aux);
            /* Preserve a compiler-visible pending test as in the real entry. */
            barrier();
            result = !READ_ONCE(step.pending);
            ebpfos_step_exit(&step);
            break;
        case S_SLOT_STAGE_JIT:
            result = target->entry(&frame, binding->prog->insnsi);
            break;
        }
        if (error) break;
        sample->checksum += result;
    }
    sample->ns = ktime_get_ns() - start;
    if (entered) binding->prog_exit(binding->prog, entered, &run_ctx);
out:
    rcu_read_unlock();
    preempt_enable();
    sample->result = result;
    sample->error = error;
    return 0;
}

static int slot_scope_info(unsigned long arg)
{
    struct s_slot_scope_info info;
    struct ebpfos_executor_root_slot *slot;
    struct ebpfos_executor_root_bundle *bundle;
    int error = 0;

    if (copy_from_user(&info, (void __user *)arg, sizeof(info)))
        return -EFAULT;
    slot = ebpfos_executor_root_lookup(info.object);
    if (!slot)
        return -ENOENT;
    rcu_read_lock();
    bundle = rcu_dereference(slot->active);
    if (!bundle || bundle->role_count != 1)
        error = -ENOENT;
    else
        info.needs_steps = bundle->roles[0].needs_steps;
    rcu_read_unlock();
    return error ?: (copy_to_user((void __user *)arg, &info, sizeof(info)) ? -EFAULT : 0);
}

static long slot_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct ebpfos_executor_root_slot *slot;
    struct s_slot_sample sample;
    struct ebpfos_component_irq_frame frame = {};
    u64 epoch, start;
    u32 result = 0;
    unsigned i;
    int error = 0;

    if (cmd == S_SLOT_SCOPE_INFO)
        return slot_scope_info(arg);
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
    if (cmd != S_SLOT_SAMPLE && cmd != S_SLOT_HOLD && cmd != S_SLOT_STAGE)
        return -ENOTTY;
    if (copy_from_user(&sample, (void __user *)arg, sizeof(sample)))
        return -EFAULT;
    if (!sample.calls || sample.calls > 4096 ||
        (cmd != S_SLOT_STAGE && sample.mode > 5))
        return -EINVAL;
    if (cmd == S_SLOT_STAGE) {
        error = slot_stage(ebpfos_executor_root_lookup(S_SLOT_OBJECT), &sample);
        if (error) return error;
        return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
    }
    if (cmd == S_SLOT_HOLD)
        atomic_set(&hold_state, 0);
    slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT);
    if (sample.mode == 4 || sample.mode == 5) {
        if (sample.mode == 5)
            slot = ebpfos_executor_root_lookup(S_SLOT_OBJECT + 2);
        WRITE_ONCE(import_slot, slot);
        atomic64_set(&import_errors, 0);
        if (sample.mode == 4)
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
