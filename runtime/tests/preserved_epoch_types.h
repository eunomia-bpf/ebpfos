/* SPDX-License-Identifier: GPL-2.0-only */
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
struct v_preserved_old {unsigned int a,b;struct v_preserved_state stable;unsigned long long spare;};
struct v_preserved_new {unsigned long long a;struct v_preserved_state stable;unsigned long long b;};
#endif
