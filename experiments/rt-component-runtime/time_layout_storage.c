/* SPDX-License-Identifier: GPL-2.0-only */
#include "time_layout_types.h"
struct timespec64 rt_time_layout_old __attribute__((section(".data.time.old")))={-3,7};
struct timespec64_v2 rt_time_layout_new __attribute__((section(".data.time.new")))={0,-3,7};
volatile struct rt_time_hold rt_time_hold __attribute__((section(".data.time.hold")))={0};
/* This fixture's complete object inventory is one pointer-free retained record.
 * The caller owns the closed, drained writer and inactive destination. */
int rt_runtime_migrate_object(unsigned int destination)
{
 if(destination==1)return rt_migrate_forward(&rt_time_layout_old,&rt_time_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_time_layout_new,&rt_time_layout_old);
 return -22;
}
