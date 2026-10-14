/* SPDX-License-Identifier: GPL-2.0-only */
#include "signal_layout_types.h"
struct rt_signal_record rt_signal_layout_old __attribute__((section(".data.signal.old")))={.state={.marker=0x53494732}};
struct rt_signal_record_v2 rt_signal_layout_new __attribute__((section(".data.signal.new")))={.state={.marker=0x53494732}};
volatile struct rt_signal_hold rt_signal_hold __attribute__((section(".data.signal.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_signal_layout_old,&rt_signal_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_signal_layout_new,&rt_signal_layout_old);
 return -22;
}
