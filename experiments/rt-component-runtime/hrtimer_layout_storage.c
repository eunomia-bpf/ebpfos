/* SPDX-License-Identifier: GPL-2.0-only */
#include "hrtimer_layout_types.h"
struct rt_hrtimer_record rt_hrtimer_layout_old __attribute__((section(".data.hrtimer.old")))={.state={.marker=0x4852544d}};
struct rt_hrtimer_record_v2 rt_hrtimer_layout_new __attribute__((section(".data.hrtimer.new")))={.state={.marker=0x4852544d}};
volatile struct rt_hrtimer_hold rt_hrtimer_hold __attribute__((section(".data.hrtimer.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_hrtimer_layout_old,&rt_hrtimer_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_hrtimer_layout_new,&rt_hrtimer_layout_old);
 return -22;
}
