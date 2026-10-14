/* SPDX-License-Identifier: GPL-2.0-only */
#include "vma_layout_types.h"
struct rt_vma_record rt_vma_layout_old __attribute__((section(".data.vma.old")))={.state={.mm={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.view={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.marker=0x564d4134}};
struct rt_vma_record_v2 rt_vma_layout_new __attribute__((section(".data.vma.new")))={.state={.mm={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.view={.total_vm=~0UL-3,.data_vm=17,.exec_vm=29,.stack_vm=37},.marker=0x564d4134}};
volatile struct rt_vma_hold rt_vma_hold __attribute__((section(".data.vma.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_vma_layout_old,&rt_vma_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_vma_layout_new,&rt_vma_layout_old);
 return -22;
}
