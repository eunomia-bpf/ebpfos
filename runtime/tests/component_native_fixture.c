// SPDX-License-Identifier: GPL-2.0-only OR MIT
/* Separate resident source-built versions; no invocation adapter. */
#include <linux/module.h>
#define BODY __attribute__((__noinline__,optnone)) __visible
#include "component_functions.h"
static int __init start(void) {return 0;}
static void __exit finish(void) {}
module_init(start);module_exit(finish);
MODULE_LICENSE("GPL");
