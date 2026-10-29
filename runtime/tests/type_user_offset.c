// SPDX-License-Identifier: GPL-2.0-only
#include "type_user_layout.h"
__attribute__((__noinline__,no_instrument_function,patchable_function_entry(5,0)))
unsigned long rt_users_offset(unsigned long unused)
{return __builtin_offsetof(struct rt_layout,b);}
