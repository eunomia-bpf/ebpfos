// SPDX-License-Identifier: GPL-2.0-only
#include "type_user_layout.h"
extern struct rt_layout v_users_values[4];
extern void v_users_pause(void);
#define ENTRY __attribute__((__noinline__,no_instrument_function,patchable_function_entry(5,0)))
static __attribute__((always_inline)) inline unsigned long layout_sum(const struct rt_layout *object)
{return (unsigned long)object->a+object->b;}
ENTRY unsigned long rt_users_read(unsigned long unused)
{
 unsigned long result=0;v_users_pause();
 for(unsigned i=0;i<4;++i)result+=layout_sum(&v_users_values[i]);
 return result;
}
ENTRY unsigned long rt_users_add(unsigned long value)
{for(unsigned i=0;i<4;++i)v_users_values[i].a+=value;return value;}
ENTRY unsigned long rt_users_offset(unsigned long unused)
{return __builtin_offsetof(struct rt_layout,b);}
