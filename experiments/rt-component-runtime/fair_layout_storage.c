/* SPDX-License-Identifier: GPL-2.0-only */
#include "fair_layout_types.h"
struct rt_fair_record rt_fair_layout_old __attribute__((section(".data.fair.old")))={.state={.marker=0x46414952}};
struct rt_fair_record_v2 rt_fair_layout_new __attribute__((section(".data.fair.new")))={.state={.marker=0x46414952}};
volatile struct rt_fair_hold rt_fair_hold __attribute__((section(".data.fair.hold")))={0};
static void refresh(struct rt_fair_storage *root)
{
 root->view.current=!root->rq.curr?0:root->rq.curr==&root->entity?1:99;
}
int rt_runtime_migrate_object(unsigned destination)
{
 int result;
 if(destination==1){result=rt_migrate_forward(&rt_fair_layout_old,&rt_fair_layout_new);if(!result)refresh(&rt_fair_layout_new.state);return result;}
 if(destination==0){result=rt_migrate_reverse(&rt_fair_layout_new,&rt_fair_layout_old);if(!result)refresh(&rt_fair_layout_old.state);return result;}
 return -22;
}
