// SPDX-License-Identifier: GPL-2.0-only
#include "type_user_layout.h"
extern struct rt_layout v_users_values[4];
extern void v_users_pause(void);
#define ENTRY __attribute__((__noinline__,no_instrument_function,patchable_function_entry(5,0)))
#ifdef RT_USERS_PRIVATE
static __attribute__((__noinline__,__no_instrument_function__)) unsigned long layout_sum(const struct rt_layout *object)
{v_users_pause();return (unsigned long)object->a+object->b;}
#else
static __attribute__((always_inline)) inline unsigned long layout_sum(const struct rt_layout *object)
{return (unsigned long)object->a+object->b;}
#endif
#ifndef RT_USERS_ONLY_ADD
ENTRY unsigned long rt_users_read(unsigned long unused)
{
 unsigned long result=0;v_users_pause();
 for(unsigned i=0;i<4;++i)result+=layout_sum(&v_users_values[i]);
 return result;
}
#endif
#ifndef RT_USERS_ONLY_READ
ENTRY unsigned long rt_users_add(unsigned long value)
{for(unsigned i=0;i<4;++i)v_users_values[i].a+=value;
#ifdef RT_USERS_PRIVATE
 return layout_sum(&v_users_values[0]);
#else
 return value;
#endif
}
#endif
