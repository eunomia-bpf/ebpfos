/* SPDX-License-Identifier: GPL-2.0-only */
#include "chacha_layout_types.h"
struct rt_chacha_record rt_chacha_layout_old __attribute__((section(".data.chacha.old")))={.state={.x=RT_CHACHA_INITIAL_WORDS}};
struct rt_chacha_record_v2 rt_chacha_layout_new __attribute__((section(".data.chacha.new")))={.reserved=0,.state={.x=RT_CHACHA_INITIAL_WORDS}};
volatile struct rt_chacha_hold rt_chacha_hold __attribute__((section(".data.chacha.hold")))={0};
/* One declared private root. Entry closure and the drained migration owner
 * are its complete users in this measurement. */
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_chacha_layout_old,&rt_chacha_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_chacha_layout_new,&rt_chacha_layout_old);
 return -22;
}
