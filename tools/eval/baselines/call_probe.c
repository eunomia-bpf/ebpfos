// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* A measurement caller, identical in every baseline arm. */
#include <linux/module.h>
#include <linux/math.h>
#include <linux/ktime.h>
#include <linux/preempt.h>
static unsigned long elapsed[16];
static unsigned long checksums[16];
static unsigned long calls = 131072;
module_param_array(elapsed, ulong, NULL, 0444);
module_param_array(checksums, ulong, NULL, 0444);
module_param(calls, ulong, 0444);
static int __init probe_init(void)
{
    unsigned sample;
    for (sample = 0; sample < ARRAY_SIZE(elapsed); sample++) {
        unsigned long i, sum = 0;
        u64 start;
        preempt_disable();
        start = ktime_get_ns();
        for (i = 0; i < calls; i++)
            sum ^= int_sqrt((i + 1) * 0x9e3779b97f4a7c15UL);
        elapsed[sample] = ktime_get_ns() - start;
        preempt_enable();
        checksums[sample] = sum;
    }
    return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Matched native int_sqrt call-loop measurement");
