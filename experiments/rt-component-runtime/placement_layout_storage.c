/* SPDX-License-Identifier: GPL-2.0-only */
#include "placement_layout_types.h"
struct rt_placement_record rt_placement_layout_old __attribute__((section(".data.placement.old")))={.state={.marker=0x504c4143}};
struct rt_placement_record_v2 rt_placement_layout_new __attribute__((section(".data.placement.new")))={.state={.marker=0x504c4143}};
volatile struct rt_placement_hold rt_placement_hold __attribute__((section(".data.placement.hold")))={0};
static void refresh(struct rt_placement_storage *root)
{
 root->view.current=!root->rq.curr?0:root->rq.curr==&root->current?1:99;
 root->view.queued=!root->rq.tasks_timeline.rb_root.rb_node?0:root->rq.tasks_timeline.rb_root.rb_node==&root->queued.run_node?1:99;
}
int rt_runtime_migrate_object(unsigned destination)
{
 int result;
 if(destination==1){result=rt_migrate_forward(&rt_placement_layout_old,&rt_placement_layout_new);if(!result)refresh(&rt_placement_layout_new.state);return result;}
 if(destination==0){result=rt_migrate_reverse(&rt_placement_layout_new,&rt_placement_layout_old);if(!result)refresh(&rt_placement_layout_old.state);return result;}
 return -22;
}
