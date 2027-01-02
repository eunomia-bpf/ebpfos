// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Identical native caller for a source member in the linked image. */
#include <linux/module.h>
#include <linux/lcm.h>
#include <linux/ktime.h>
#include <linux/preempt.h>

static unsigned long elapsed, checksum;
static unsigned long calls = 131072;
module_param(elapsed, ulong, 0444);
module_param(checksum, ulong, 0444);
module_param(calls, ulong, 0444);

static int __init probe_init(void)
{
 unsigned long sum = 0, i;
 u64 start;
 preempt_disable();
 start = ktime_get_ns();
 for (i = 0; i < calls; ++i)
  sum ^= lcm(i + 1, i * 17 + 1);
 elapsed = ktime_get_ns() - start;
 preempt_enable();
 checksum = sum;
 return 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init);
module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Matched native caller for the linked source lcm member");
