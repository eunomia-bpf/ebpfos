// SPDX-License-Identifier: GPL-2.0-only
/* KVM test owner: use records emitted by the C++ native binding pass.
 * There is no native prototype, copied Linux body or caller-supplied IP here.
 * Roots remain alive for this guest. Clear a binding, then quiesce its root
 * before retiring any admission; the stable root slot is never freed here.
 */
#include <linux/ebpfos.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include "cohort_bindings.h"

struct native_binding {
    const char *name;
    struct ebpfos_executor_root_slot **storage;
    u64 *compiled, *fallback;
    u32 *native_id;
    u64 role;
};
extern const struct native_binding __start_ebpfos_native_bindings[] __weak;
extern const struct native_binding __stop_ebpfos_native_bindings[] __weak;
static const struct native_binding *bindings;
static u64 *objects;
static unsigned count;
static DEFINE_MUTEX(owner_lock);

static long control(struct file *file, unsigned int cmd, unsigned long argument)
{
    struct ebpfos_cohort_binding request;
    const struct native_binding *binding = NULL;
    struct ebpfos_executor_root_slot *slot;
    int error = 0;
    unsigned i;

    (void)file;
    if (copy_from_user(&request, (void __user *)argument, sizeof(request))) return -EFAULT;
    request.function[sizeof(request.function) - 1] = 0;
    mutex_lock(&owner_lock);
    for (i = 0; i < count; i++)
        if (!strcmp(bindings[i].name, request.function)) {
            if (binding) { error = -ENOTUNIQ; goto done; }
            binding = &bindings[i];
        }
    if (!binding) { error = -ENOENT; goto done; }
    switch (cmd) {
    case EBPFOS_COHORT_BIND:
        slot = ebpfos_executor_root_lookup(request.object_id);
        if (!slot) { error = -ENOENT; goto done; }
        smp_store_release(binding->storage, slot);
        objects[binding - bindings] = request.object_id;
        break;
    case EBPFOS_COHORT_CLEAR:
        smp_store_release(binding->storage, NULL);
        objects[binding - bindings] = 0;
        break;
    case EBPFOS_COHORT_STATS:
        break;
    default:
        error = -ENOTTY;
        goto done;
    }
    request.object_id = objects[binding - bindings];
    request.compiled = READ_ONCE(*binding->compiled);
    request.fallback = READ_ONCE(*binding->fallback);
    request.native_btf_id = READ_ONCE(*binding->native_id);
    if (copy_to_user((void __user *)argument, &request, sizeof(request))) error = -EFAULT;
done:
    mutex_unlock(&owner_lock);
    return error;
}
static const struct file_operations operations = {
    .owner = THIS_MODULE, .unlocked_ioctl = control,
};
static struct miscdevice device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "ebpfos-cohort", .fops = &operations,
};
static int __init cohort_owner_init(void)
{
    int error;
    bindings = __start_ebpfos_native_bindings;
    if (!bindings || !__stop_ebpfos_native_bindings) return -ENOENT;
    count = __stop_ebpfos_native_bindings - bindings;
    objects = kcalloc(count, sizeof(*objects), GFP_KERNEL);
    if (!objects) return -ENOMEM;
    error = misc_register(&device);
    if (error) { kfree(objects); return error; }
    pr_info("EBPFOS_COHORT_OWNER native_bindings=%u\n", count);
    return 0;
}
late_initcall(cohort_owner_init);
MODULE_LICENSE("GPL");
