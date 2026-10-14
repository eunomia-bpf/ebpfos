/* SPDX-License-Identifier: GPL-2.0-only */
#include "protection_layout_types.h"
struct rt_protection_record rt_protection_layout_old __attribute__((section(".data.protection.old")))={.state={.marker=0x50525432}};
struct rt_protection_record_v2 rt_protection_layout_new __attribute__((section(".data.protection.new")))={.state={.marker=0x50525432}};
volatile struct rt_protection_hold rt_protection_hold __attribute__((section(".data.protection.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_protection_layout_old,&rt_protection_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_protection_layout_new,&rt_protection_layout_old);
 return -22;
}
