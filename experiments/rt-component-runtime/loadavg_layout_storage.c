/* SPDX-License-Identifier: GPL-2.0-only */
#include "loadavg_layout_types.h"
struct rt_loadavg_record rt_loadavg_layout_old __attribute__((section(".data.loadavg.old")))={.state={.marker=0x4c4f4144}};
struct rt_loadavg_record_v2 rt_loadavg_layout_new __attribute__((section(".data.loadavg.new")))={.state={.marker=0x4c4f4144}};
volatile struct rt_loadavg_hold rt_loadavg_hold __attribute__((section(".data.loadavg.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_loadavg_layout_old,&rt_loadavg_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_loadavg_layout_new,&rt_loadavg_layout_old);
 return -22;
}
