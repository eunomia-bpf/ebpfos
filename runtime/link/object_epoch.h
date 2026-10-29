/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_EPOCH_H
#define RT_OBJECT_EPOCH_H
#include "epoch_population.h"
/* Native owner metadata, separate from the managed payload. Version IDs name
 * the owner's prepared layout/conversion generations; the link plan retains
 * their BTF hashes. Zero is invalid, including during conversion or after free.
 *
 * Call only at first access, under the owner's existing exclusion, after all
 * operations/aliases using the previous layout have drained. Publish/cache
 * ordinary methods only on success. There is no helper on an ordinary call.
 * The action must isolate this object's undo state before APPLY can fail and
 * restore it on UNDO. A failed UNDO invalidates the tag: no layout may run.
 * Native allocation, lifetime, complete users and quietness remain contracts.
 */
struct rt_epoch_object { unsigned long long version; };
typedef int (*rt_epoch_object_action)(void *context,unsigned int action);
static inline void rt_epoch_object_init(struct rt_epoch_object *object,unsigned long long version)
{object->version=version;}
static inline void rt_epoch_object_forget(struct rt_epoch_object *object)
{object->version=0;}
static inline int rt_epoch_object_migrate(struct rt_epoch_object *object,
 unsigned long long from,unsigned long long to,rt_epoch_object_action action,void *context)
{
 if(!object||!from||!to)return -22;
 if(object->version==to)return 0;
 if(object->version!=from)return -116;
 if(!action)return -22;
 object->version=0;
 int error=action(context,RT_EPOCH_APPLY);
 if(error){
  int undo=action(context,RT_EPOCH_UNDO);
  if(!undo)object->version=from;
  return undo?undo:error;
 }
 object->version=to;return 0;
}
#endif
