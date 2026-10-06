// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic owner. Binding symbols are LLVM output, not manual entries. */
#include <linux/ebpfos.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/ktime.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/preempt.h>
#include <linux/string.h>
#include <linux/uaccess.h>
#include "aggregate-result-fixture.h"

extern struct s_result_integer S_RESULT_INTEGER_CALL(u64), S_RESULT_INTEGER_ORACLE(u64);
extern union s_result_union S_RESULT_UNION_CALL(u64), S_RESULT_UNION_ORACLE(u64);
extern struct s_result_small S_RESULT_SMALL_CALL(u64), S_RESULT_SMALL_ORACLE(u64);
extern struct s_result_wide S_RESULT_WIDE_CALL(u64), S_RESULT_WIDE_ORACLE(u64);
extern struct ebpfos_executor_root_slot *S_RESULT_INTEGER_SLOT, *S_RESULT_UNION_SLOT, *S_RESULT_SMALL_SLOT;
extern struct ebpfos_executor_root_slot *S_RESULT_WIDE_SLOT;
extern u64 S_RESULT_INTEGER_COMPILED, S_RESULT_INTEGER_FALLBACK;
extern u64 S_RESULT_UNION_COMPILED, S_RESULT_UNION_FALLBACK;
extern u64 S_RESULT_SMALL_COMPILED, S_RESULT_SMALL_FALLBACK;
extern u64 S_RESULT_WIDE_COMPILED, S_RESULT_WIDE_FALLBACK;

static long result_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct s_result_sample sample;
    struct ebpfos_executor_root_slot **binding, *slot;
    u64 *compiled, *fallback, start;

    if (copy_from_user(&sample, (void __user *)arg, sizeof(sample))) return -EFAULT;
    if (sample.kind > 3) return -EINVAL;
    binding = sample.kind == 0 ? &S_RESULT_INTEGER_SLOT :
        sample.kind == 1 ? &S_RESULT_UNION_SLOT :
        sample.kind == 2 ? &S_RESULT_SMALL_SLOT : &S_RESULT_WIDE_SLOT;
    compiled = sample.kind == 0 ? &S_RESULT_INTEGER_COMPILED :
        sample.kind == 1 ? &S_RESULT_UNION_COMPILED :
        sample.kind == 2 ? &S_RESULT_SMALL_COMPILED : &S_RESULT_WIDE_COMPILED;
    fallback = sample.kind == 0 ? &S_RESULT_INTEGER_FALLBACK :
        sample.kind == 1 ? &S_RESULT_UNION_FALLBACK :
        sample.kind == 2 ? &S_RESULT_SMALL_FALLBACK : &S_RESULT_WIDE_FALLBACK;
    if (cmd == S_RESULT_BIND) {
        slot = ebpfos_executor_root_lookup(S_RESULT_OBJECT + sample.kind);
        if (!slot) return -ENOENT;
        smp_store_release(binding, slot);
        return 0;
    }
    if (cmd != S_RESULT_CHECK && cmd != S_RESULT_TIME && cmd != S_RESULT_STATS) return -ENOTTY;
    if (cmd != S_RESULT_STATS) {
        if (!sample.calls || sample.calls > 4096) return -EINVAL;
        sample.checksum = 0;
        sample.mismatches = 0;
        preempt_disable();
        start = ktime_get_ns();
        for (unsigned i = 0; i < sample.calls; i++) {
            u64 seed = 0xfedcba9812345678ULL + i * 0x9e3779b9ULL;
            if (!sample.kind) {
                struct s_result_integer actual = sample.native ?
                    S_RESULT_INTEGER_ORACLE(seed) : S_RESULT_INTEGER_CALL(seed);
                sample.checksum += actual.nested.lanes[0] + actual.nested.lanes[1] +
                    actual.number + actual.flag + actual.reserved;
                if (cmd == S_RESULT_CHECK) {
                    struct s_result_integer expected = S_RESULT_INTEGER_ORACLE(seed);
                    sample.mismatches += memcmp(&actual, &expected, sizeof(actual)) != 0;
                }
            } else if (sample.kind == 1) {
                union s_result_union actual = sample.native ?
                    S_RESULT_UNION_ORACLE(seed) : S_RESULT_UNION_CALL(seed);
                sample.checksum += actual.bits;
                if (cmd == S_RESULT_CHECK)
                    sample.mismatches += actual.bits != S_RESULT_UNION_ORACLE(seed).bits;
            } else if (sample.kind == 2) {
                struct s_result_small actual = sample.native ?
                    S_RESULT_SMALL_ORACLE(seed) : S_RESULT_SMALL_CALL(seed);
                sample.checksum += actual.number + actual.flag + actual.reserved;
                if (cmd == S_RESULT_CHECK) {
                    struct s_result_small expected = S_RESULT_SMALL_ORACLE(seed);
                    sample.mismatches += memcmp(&actual, &expected, sizeof(actual)) != 0;
                }
            } else {
                struct s_result_wide actual = sample.native ?
                    S_RESULT_WIDE_ORACLE(seed) : S_RESULT_WIDE_CALL(seed);
                sample.checksum += actual.first + actual.second;
                if (cmd == S_RESULT_CHECK) {
                    struct s_result_wide expected = S_RESULT_WIDE_ORACLE(seed);
                    sample.mismatches += memcmp(&actual, &expected, sizeof(actual)) != 0;
                }
            }
        }
        sample.ns = ktime_get_ns() - start;
        preempt_enable();
    }
    sample.compiled = READ_ONCE(*compiled);
    sample.fallback = READ_ONCE(*fallback);
    return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
}
static const struct file_operations result_ops = {
    .owner = THIS_MODULE, .unlocked_ioctl = result_ioctl,
};
static struct miscdevice result_device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "s-aggregate-result", .fops = &result_ops,
};
static void *unsupported_targets[2];
static int __init result_init(void)
{
    /* Keep the actual unsupported native prototypes in this LTO image.
     * The test never calls them; stock admission must reject their ABI.
     */
    WRITE_ONCE(unsupported_targets[0], s_return_pointer_record);
    WRITE_ONCE(unsupported_targets[1], s_return_unaligned);
    return misc_register(&result_device);
}
device_initcall(result_init);
