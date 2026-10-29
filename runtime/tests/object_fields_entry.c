// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/kprobes.h>
#ifdef RT_DF_ORACLE
#define DF_LOGICAL 1
#endif
#define DF_METHOD rt_df_step
#define DF_ATTRIBUTE __attribute__((__noinline__,patchable_function_entry(5,0))) __visible notrace
#include "object_fields_source.h"
NOKPROBE_SYMBOL(rt_df_step);
