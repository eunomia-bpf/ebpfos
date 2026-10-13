/* SPDX-License-Identifier: GPL-2.0-only */
#include "wheel_layout_types.h"
struct rt_wheel_record rt_wheel_layout_old __attribute__((section(".data.wheel.old")))={7,3};
struct rt_wheel_record_v2 rt_wheel_layout_new __attribute__((section(".data.wheel.new")))={0,7,3};
volatile struct rt_wheel_hold rt_wheel_hold __attribute__((section(".data.wheel.hold")))={0};
/* One pointer-free retained object is this component's complete inventory.
 * The compiled caller owns the closed, drained writer and inactive storage. */
int rt_runtime_migrate_object(unsigned int destination)
{
 if(destination==1)return rt_migrate_forward(&rt_wheel_layout_old,&rt_wheel_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_wheel_layout_new,&rt_wheel_layout_old);
 return -22;
}
