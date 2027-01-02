// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/module.h>
#include <linux/kprobes.h>
#ifdef RT_DF_ORACLE
#define DF_LOGICAL 1
#endif
#define DF_METHOD rt_df_step
#ifdef RT_DF_OFFSETS
#define DF_OFFSET_HELPER rt_df_offset_entry
#endif
#define DF_ATTRIBUTE __attribute__((__noinline__,patchable_function_entry(5,0))) __visible notrace
#include "object_fields_source.h"
NOKPROBE_SYMBOL(rt_df_step);
#if defined(RT_DF_MIXED) && defined(RT_DF_ORACLE)
/* The original source operations rebuilt against the oracle's live layout. */
#undef DF_METHOD
#define DF_METHOD rt_df_step_original
#undef DF_ADDITIONS
#define DF_ADDITIONS 0
#undef DF_ATTRIBUTE
#define DF_ATTRIBUTE __attribute__((__noinline__))
#include "object_fields_source.h"
#endif
