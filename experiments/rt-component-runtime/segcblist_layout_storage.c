/* SPDX-License-Identifier: GPL-2.0-only */
#include "segcblist_layout_types.h"
struct rt_segcblist_record rt_segcblist_layout_old __attribute__((section(".data.seg.old")))={.state={.magic=0x53474342}};
struct rt_segcblist_record_v2 rt_segcblist_layout_new __attribute__((section(".data.seg.new")))={.state={.magic=0x53474342}};
volatile struct rt_segcblist_hold rt_segcblist_hold __attribute__((section(".data.segcblist.hold")))={0};
/* Test observations compare actual rebased pointers to actual target members. */
static unsigned node_index(struct rt_segcblist_storage *root,struct callback_head *node)
{
 if(!node)return 0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(node==&(*root).nodes[i])return i+1;
 return 99;
}
static unsigned tail_index(struct rt_segcblist_storage *root,struct callback_head **tail)
{
 if(tail==&(*root).list.head)return 0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(tail==&(*root).nodes[i].next)return i+1;
 return 99;
}
static void refresh(struct rt_segcblist_storage *root)
{
 struct rcu_segcblist *list=&(*root).list;
 struct rt_segcblist_view *view=&(*root).view;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<4;++i){view->seq[i]=list->gp_seq[i];view->lengths[i]=list->seglen[i];view->tails[i]=tail_index(root,list->tails[i]);}
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)view->next[i]=node_index(root,(*root).nodes[i].next);
 view->head=node_index(root,list->head);view->flags=list->flags;view->null_functions=0;
#pragma clang loop unroll(full)
 for(unsigned i=0;i<8;++i)if(!(*root).nodes[i].func)view->null_functions++;
 view->total=list->len;view->ready=1;
}
int rt_runtime_migrate_object(unsigned destination)
{
 int result;
 if(destination==1){result=rt_migrate_forward(&rt_segcblist_layout_old,&rt_segcblist_layout_new);if(!result)refresh(&rt_segcblist_layout_new.state);return result;}
 if(destination==0){result=rt_migrate_reverse(&rt_segcblist_layout_new,&rt_segcblist_layout_old);if(!result)refresh(&rt_segcblist_layout_old.state);return result;}
 return -22;
}
