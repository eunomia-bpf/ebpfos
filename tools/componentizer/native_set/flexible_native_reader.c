// SPDX-License-Identifier: GPL-2.0-only
#include "flexible_native_fields.h"
extern struct mm_struct init_mm;
unsigned long flexible_read(unsigned long input);
__attribute__((__visibility__("default"))) noinline unsigned long flexible_read(unsigned long input)
{
 return flexible_native_field(&init_mm, input);
}
