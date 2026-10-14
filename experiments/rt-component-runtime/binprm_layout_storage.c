/* SPDX-License-Identifier: GPL-2.0-only */
#include "binprm_layout_types.h"
struct rt_binprm_record rt_binprm_layout_old __attribute__((section(".data.binprm.old")))={.state=RT_BINPRM_INITIAL_STATE};
struct rt_binprm_record_v2 rt_binprm_layout_new __attribute__((section(".data.binprm.new")))={.state=RT_BINPRM_INITIAL_STATE};
#ifdef RT_BINPRM_OBJECTS
struct rt_binprm_record rt_binprm_layout_old1 __attribute__((section(".data.binprm.old")))={.state=RT_BINPRM_INITIAL_STATE};
struct rt_binprm_record rt_binprm_layout_old2 __attribute__((section(".data.binprm.old")))={.state=RT_BINPRM_INITIAL_STATE};
struct rt_binprm_record_v2 rt_binprm_layout_new1 __attribute__((section(".data.binprm.new")))={.state=RT_BINPRM_INITIAL_STATE};
struct rt_binprm_record_v2 rt_binprm_layout_new2 __attribute__((section(".data.binprm.new")))={.state=RT_BINPRM_INITIAL_STATE};
#endif
volatile struct rt_binprm_hold rt_binprm_hold __attribute__((section(".data.binprm.hold")))={0};
/* One owned object, no aliases or non-null pointers in this fixture. Non-null
 * references require a different migration policy and are refused pre-store. */
int rt_runtime_migrate_object(unsigned int destination
#ifdef RT_BINPRM_OBJECTS
 ,unsigned int object
#endif
 )
{
#ifdef RT_BINPRM_OBJECTS
 if(object==1){
  if(destination==1)return rt_migrate_forward(&rt_binprm_layout_old1,&rt_binprm_layout_new1);
  if(destination==0)return rt_migrate_reverse(&rt_binprm_layout_new1,&rt_binprm_layout_old1);
  return -22;
 }
 if(object==2){
  if(destination==1)return rt_migrate_forward(&rt_binprm_layout_old2,&rt_binprm_layout_new2);
  if(destination==0)return rt_migrate_reverse(&rt_binprm_layout_new2,&rt_binprm_layout_old2);
  return -22;
 }
 if(object)return -22;
#endif
 if(destination==1)return rt_migrate_forward(&rt_binprm_layout_old,&rt_binprm_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_binprm_layout_new,&rt_binprm_layout_old);
 return -22;
}
