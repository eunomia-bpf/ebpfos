// SPDX-License-Identifier: GPL-2.0-only
/* Test owner only. Symbol macros come from the compiler's binding report. */
#include <linux/ebpfos.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/ktime.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/preempt.h>
#include <linux/uaccess.h>
#include "bridge-fixture.h"

struct s_native_object { u64 value; };
struct s_native_packed { u8 tag; u64 value; } __packed;
struct s_native_pair { u64 a, b; };
extern u64 S_BRIDGE_SCALAR_CALL(struct s_native_object *, s32);
extern u64 S_BRIDGE_SCALAR_ORACLE(struct s_native_object *, s32);
extern struct s_native_object *S_BRIDGE_POINTER_CALL(struct s_native_object *, s32);
extern struct s_native_object *S_BRIDGE_POINTER_ORACLE(struct s_native_object *, s32);
extern struct ebpfos_executor_root_slot *S_BRIDGE_SCALAR_SLOT, *S_BRIDGE_POINTER_SLOT;
extern u64 S_BRIDGE_SCALAR_COMPILED, S_BRIDGE_SCALAR_FALLBACK;
extern u64 S_BRIDGE_POINTER_COMPILED, S_BRIDGE_POINTER_FALLBACK;
extern u64 S_BRIDGE_PACKED_CALL(u64, struct s_native_packed, u64);
extern u64 S_BRIDGE_PACKED_ORACLE(u64, struct s_native_packed, u64);
extern struct ebpfos_executor_root_slot *S_BRIDGE_PACKED_SLOT;
extern u64 S_BRIDGE_PACKED_COMPILED, S_BRIDGE_PACKED_FALLBACK;
extern u64 S_BRIDGE_MIXED_CALL(struct s_native_pair, u64, u64, u64, u64, u64, struct s_native_object *);
extern u64 S_BRIDGE_MIXED_ORACLE(struct s_native_pair, u64, u64, u64, u64, u64, struct s_native_object *);
extern struct ebpfos_executor_root_slot *S_BRIDGE_MIXED_SLOT;
extern u64 S_BRIDGE_MIXED_COMPILED, S_BRIDGE_MIXED_FALLBACK;

static long bridge_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
    struct s_bridge_sample sample;
    struct ebpfos_executor_root_slot **binding, *slot;
    u64 *compiled, *fallback;
    (void)file;
    if (copy_from_user(&sample, (void __user *)arg, sizeof(sample))) return -EFAULT;
    if (sample.kind > 5 || (sample.kind == 5 && cmd != S_BRIDGE_TIME)) return -EINVAL;
    binding = sample.kind ? &S_BRIDGE_POINTER_SLOT : &S_BRIDGE_SCALAR_SLOT;
    compiled = sample.kind ? &S_BRIDGE_POINTER_COMPILED : &S_BRIDGE_SCALAR_COMPILED;
    fallback = sample.kind ? &S_BRIDGE_POINTER_FALLBACK : &S_BRIDGE_SCALAR_FALLBACK;
    if (sample.kind == 3) {
        binding = &S_BRIDGE_PACKED_SLOT;
        compiled = &S_BRIDGE_PACKED_COMPILED;
        fallback = &S_BRIDGE_PACKED_FALLBACK;
    }
    if (sample.kind == 4 && cmd != S_BRIDGE_TIME) {
        binding = &S_BRIDGE_MIXED_SLOT;
        compiled = &S_BRIDGE_MIXED_COMPILED;
        fallback = &S_BRIDGE_MIXED_FALLBACK;
    }
    switch (cmd) {
    case S_BRIDGE_BIND:
        slot = ebpfos_executor_root_lookup(S_BRIDGE_OBJECT +
                (sample.kind == 4 ? 3 : sample.kind == 3 ? 2 : !!sample.kind));
        if (!slot) return -ENOENT;
        smp_store_release(binding, slot);
        return 0;
    case S_BRIDGE_CHECK:
        if (!sample.calls || sample.calls > 4096) return -EINVAL;
        sample.mismatches = 0;
        for (unsigned i = 0; i < sample.calls; i++) {
            struct s_native_object object = {.value = 0xfedcba9812345678ULL + i};
            if (sample.kind == 4) {
                struct s_native_pair pair = {.a = object.value, .b = i};
                struct s_native_object *input = i % 2 ? &object : NULL;
                u64 expected = S_BRIDGE_MIXED_ORACLE(pair, i, i*3, i*5, i*7, i*11, input);
                sample.mismatches += S_BRIDGE_MIXED_CALL(pair, i, i*3, i*5, i*7, i*11, input) != expected;
            } else if (sample.kind == 3) {
                struct s_native_packed payload = {.tag = i, .value = object.value};
                u64 prefix = object.value * 13, suffix = object.value * 17;
                u64 expected = S_BRIDGE_PACKED_ORACLE(prefix, payload, suffix);
                u64 actual = S_BRIDGE_PACKED_CALL(prefix, payload, suffix);
                sample.mismatches += actual != expected;
            } else if (!sample.kind) {
                struct s_native_object *input = i % 2 ? &object : NULL;
                s32 tag = (s32)i - 500;
                u64 expected = S_BRIDGE_SCALAR_ORACLE(input, tag);
                sample.mismatches += S_BRIDGE_SCALAR_CALL(input, tag) != expected;
            } else {
                struct s_native_object *input = sample.kind == 2 || i % 4 < 2 ? NULL : &object;
                s32 choose = i % 2;
                struct s_native_object *expected = S_BRIDGE_POINTER_ORACLE(input, choose);
                sample.mismatches += S_BRIDGE_POINTER_CALL(input, choose) != expected;
            }
        }
        break;
    case S_BRIDGE_TIME: {
        struct s_native_object object = {.value = 0xfedcba9812345678ULL};
        u64 start;
        if (!sample.calls || sample.calls > 4096) return -EINVAL;
        sample.checksum = 0;
        preempt_disable();
        start = ktime_get_ns();
        for (unsigned i = 0; i < sample.calls; i++) {
            /* Vary the source argument so a pure native control cannot be
             * hoisted out of the loop. The ordinary source remains intact.
             */
            s32 tag = (s32)i - 100;
            if (sample.kind < 2) {
                sample.checksum += sample.kind ? S_BRIDGE_SCALAR_CALL(&object, tag) :
                                                S_BRIDGE_SCALAR_ORACLE(&object, tag);
            } else if (sample.kind < 4) {
                struct s_native_packed payload = {.tag = i, .value = object.value + i};
                sample.checksum += sample.kind == 3 ? S_BRIDGE_PACKED_CALL(i, payload, i * 17) :
                                                     S_BRIDGE_PACKED_ORACLE(i, payload, i * 17);
            } else {
                struct s_native_object *result = sample.kind == 5 ?
                    S_BRIDGE_POINTER_CALL(&object, i & 1) :
                    S_BRIDGE_POINTER_ORACLE(&object, i & 1);
                sample.checksum += result ? result->value : 0;
            }
        }
        sample.ns = ktime_get_ns() - start;
        preempt_enable();
        break;
    }
    case S_BRIDGE_STATS:
        break;
    default:
        return -ENOTTY;
    }
    /* Timing kinds select paired native/compiled scalar, packed and pointer paths. */
    if (cmd == S_BRIDGE_TIME) {
        compiled = sample.kind < 2 ? &S_BRIDGE_SCALAR_COMPILED : sample.kind < 4 ?
                   &S_BRIDGE_PACKED_COMPILED : &S_BRIDGE_POINTER_COMPILED;
        fallback = sample.kind < 2 ? &S_BRIDGE_SCALAR_FALLBACK : sample.kind < 4 ?
                   &S_BRIDGE_PACKED_FALLBACK : &S_BRIDGE_POINTER_FALLBACK;
    }
    sample.compiled = READ_ONCE(*compiled);
    sample.fallback = READ_ONCE(*fallback);
    return copy_to_user((void __user *)arg, &sample, sizeof(sample)) ? -EFAULT : 0;
}
static const struct file_operations bridge_ops = {
    .owner = THIS_MODULE, .unlocked_ioctl = bridge_ioctl,
};
static struct miscdevice bridge_device = {
    .minor = MISC_DYNAMIC_MINOR, .name = "s-compiled-bridge", .fops = &bridge_ops,
};
static int __init bridge_init(void) { return misc_register(&bridge_device); }
late_initcall(bridge_init);
