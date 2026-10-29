/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef FLEXIBLE_NATIVE_FIELDS_H
#define FLEXIBLE_NATIVE_FIELDS_H
#include <linux/mm_types.h>
static inline unsigned long flexible_native_field(struct mm_struct *mm, unsigned long input)
{
 return mm->start_code ^ (mm->end_code + input);
}
#endif
