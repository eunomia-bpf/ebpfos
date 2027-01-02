/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef ARRAY_NATIVE_FIELDS_H
#define ARRAY_NATIVE_FIELDS_H
#include <asm/pgtable.h>
static inline unsigned long array_native_field(pgd_t *table, unsigned long input)
{
 return table[PTRS_PER_PGD - 1].pgd ^ input;
}
#endif
