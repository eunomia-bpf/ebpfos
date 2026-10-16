// SPDX-License-Identifier: GPL-2.0-only
/* A separately compiled consumer must recognize tables made by the runtime. */
#include <linux/module.h>
#include <linux/filter.h>
#include <linux/btf.h>
#include "function_views.h"
struct file *pp_view_peer_get(u32 descriptor);
struct file *pp_view_peer_get(u32 descriptor)
{return ebpfos_function_view_get(descriptor);}
EXPORT_SYMBOL_GPL(pp_view_peer_get);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Separate compilation unit for process-view consumption");
