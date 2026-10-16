/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <linux/types.h>
#define PP_SELECT 0x505001
#define PP_MEASURE 0x505002
struct pp_select { __s32 program; __u32 native_function, compiled_function, version; };
struct pp_measure { __u64 cycles, calls, tsc_khz; __s64 sum; };
