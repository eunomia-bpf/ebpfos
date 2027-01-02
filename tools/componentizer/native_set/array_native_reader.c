// SPDX-License-Identifier: MIT
#include "array_native_fields.h"
unsigned long flexible_read(unsigned long input);
__attribute__((__visibility__("default"))) noinline unsigned long flexible_read(unsigned long input)
{
 return array_native_field(init_top_pgt, input);
}
