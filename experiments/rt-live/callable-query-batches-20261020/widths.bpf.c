// SPDX-License-Identifier: GPL-2.0-only
#if WIDTH==8
#define task_struct task_struct___rt_byte
#elif WIDTH==16
#define task_struct task_struct___rt_half
#endif
#include "../parser-size-batches-20261020/widths.bpf.c"
