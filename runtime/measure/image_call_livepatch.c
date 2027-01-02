// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Original source body for the matched lcm livepatch measurement. */
#include <linux/module.h>
#include <linux/livepatch.h>
#define lcm wk_live_lcm
#define lcm_not_zero wk_live_lcm_not_zero
#include "original-source.c"

static struct klp_func functions[] = {
 { .old_name = "lcm", .new_func = wk_live_lcm }, {}
};
static struct klp_object objects[] = { { .funcs = functions }, {} };
static struct klp_patch patch = {
 .mod = THIS_MODULE, .objs = objects, .replace = true
};
static int __init start(void) { return klp_enable_patch(&patch); }
static void __exit stop(void) {}
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_INFO(livepatch, "Y");
