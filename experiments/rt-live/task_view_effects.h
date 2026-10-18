/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_VIEW_EFFECTS_H
#define RT_TASK_VIEW_EFFECTS_H
#include "task_view_trial.h"
/* Cold, task-private composition of a view trial and a caller-supplied inverse.
 * Use this API exclusively for the owner's active trial. All trial-owner
 * restrictions apply. The caller quiesces users of the affected object graph
 * and keeps that graph, callbacks and arguments alive until finish succeeds.
 * Apply/undo return zero or a negative errno, return normally, and publish their
 * partial progress before returning. Undo must resume its own completed prefix
 * after failure. No effects are inferred from a syscall result or code change.
 * This journal is not durable and does not recover from task/process death.
 */
struct rt_task_view_effect_trial {
 struct rt_task_view_owner *owner;
 int (*undo)(void *);
 void *argument;
 int active,applied,undone;
};
#define RT_TASK_VIEW_EFFECT_TRIAL_INITIALIZER {0,0,0,0,0,0}
static inline int rt_task_view_effect_begin(struct rt_task_view_effect_trial *trial,
 struct rt_task_view_owner *owner,struct bpf_object *manager,int candidate,
 int (*apply)(void *),int (*undo)(void *),void *argument)
{
 if(trial->active)return -EBUSY;
 if(!apply||!undo)return -EINVAL;
 if(owner->active)return -EBUSY;
 int rc=rt_task_view_trial_begin(owner,manager,candidate);
 if(!owner->active)return rc; /* No dispatch and no effects to recover. */
 trial->owner=owner;trial->undo=undo;trial->argument=argument;
 trial->active=1;trial->applied=0;trial->undone=1;
 if(rc)return rc; /* Lost selection reply: retain the code journal only. */
 trial->undone=0; /* Arm inverse before apply can publish any effect. */
 rc=apply(argument);if(rc)return rc;
 trial->applied=1;return 0;
}
static inline int rt_task_view_effect_finish(struct rt_task_view_effect_trial *trial,
 struct bpf_object *manager,int keep)
{
 if(!trial->active)return -EINVAL;
 if(keep&&!trial->applied)return -EOWNERDEAD;
 if(!keep){
  /* Any rollback attempt irrevocably closes commit, including partial undo. */
  trial->applied=0;trial->owner->published=0;
  if(!trial->undone){int rc=trial->undo(trial->argument);if(rc)return rc;trial->undone=1;}
 }
 int rc=rt_task_view_trial_finish(trial->owner,manager,keep);if(rc)return rc;
 trial->owner=0;trial->undo=0;trial->argument=0;
 trial->active=trial->applied=trial->undone=0;return 0;
}
#endif
