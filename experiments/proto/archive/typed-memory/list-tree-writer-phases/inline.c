/* SPDX-License-Identifier: GPL-2.0-only */
/* Unmodified Linux inline algorithms; userspace compatibility includes. */
#include <linux/list.h>
#include <linux/rbtree.h>
void proto_list_init(struct list_head *n) { INIT_LIST_HEAD(n); }
void proto_list_add(struct list_head *n,struct list_head *h) { list_add_tail(n,h); }
void proto_list_del(struct list_head *n) { list_del(n); }
void proto_hlist_init(struct hlist_node *n) { INIT_HLIST_NODE(n); }
void proto_hlist_add(struct hlist_node *n,struct hlist_head *h) { hlist_add_head(n,h); }
void proto_hlist_del(struct hlist_node *n) { hlist_del_init(n); }
void proto_rb_clear(struct rb_node *n) { RB_CLEAR_NODE(n); }
void proto_rb_link(struct rb_node *n,struct rb_node *p,struct rb_node **link) { rb_link_node(n,p,link); }
