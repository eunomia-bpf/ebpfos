/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef FLEXIBLE_NATIVE_FIELDS_H
#define FLEXIBLE_NATIVE_FIELDS_H
#include <linux/mm_types.h>
static inline unsigned long flexible_native_field(struct mm_struct *mm, unsigned long input)
{
 switch (input & 3) {
 case 0: return mm->start_code;
 case 1: return mm->end_code;
 case 2: return mm->end_data;
 default: return mm->brk;
 }
}
#endif
