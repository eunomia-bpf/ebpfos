/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef PRESERVED_EPOCH_TYPES_H
#define PRESERVED_EPOCH_TYPES_H
#include <linux/list.h>
#include <linux/spinlock.h>
#include <linux/refcount.h>
struct v_preserved_state {
 struct list_head node;
 spinlock_t lock;
 refcount_t refs;
 void *owner;
};
#ifdef RT_DYNAMIC_NESTED
struct v_nested_old_cell {unsigned int c,d;};
struct v_nested_new_cell {unsigned long long c,d;};
struct v_nested_old_payload {struct v_nested_old_cell cells[2];};
struct v_nested_new_payload {struct v_nested_new_cell cells[2];};
struct v_preserved_old {unsigned int a,b;struct v_preserved_state stable;
 struct v_nested_old_payload data;unsigned long long spare[3];};
struct v_preserved_new {unsigned long long a;struct v_preserved_state stable;
 struct v_nested_new_payload data;unsigned long long b;};
#elif defined(RT_DYNAMIC_GROW)
struct v_preserved_old {unsigned int a,b;struct v_preserved_state stable;};
struct v_preserved_new {unsigned long long a;struct v_preserved_state stable;unsigned long long b;};
#else
struct v_preserved_old {unsigned int a,b;struct v_preserved_state stable;unsigned long long spare;};
struct v_preserved_new {unsigned long long a;struct v_preserved_state stable;unsigned long long b;};
#endif
#endif
