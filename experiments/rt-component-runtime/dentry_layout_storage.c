/* SPDX-License-Identifier: GPL-2.0-only */
#include "dentry_layout_types.h"
struct rt_dentry_record rt_dentry_layout_old __attribute__((section(".data.dentry.old")))={.state={.marker=0x44454e54}};
struct rt_dentry_record_v2 rt_dentry_layout_new __attribute__((section(".data.dentry.new")))={.state={.marker=0x44454e54}};
volatile struct rt_dentry_hold rt_dentry_hold __attribute__((section(".data.dentry.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_dentry_layout_old,&rt_dentry_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_dentry_layout_new,&rt_dentry_layout_old);
 return -22;
}
