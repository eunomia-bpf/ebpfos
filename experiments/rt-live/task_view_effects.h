/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_VIEW_EFFECTS_H
#define RT_TASK_VIEW_EFFECTS_H
#include "task_view_trial.h"
#include <sys/syscall.h>
/* Cold, task-private composition of a view trial and a caller-supplied inverse.
 * Use this API exclusively for the owner's active trial. All trial-owner
 * restrictions apply. The caller quiesces users of the affected object graph
 * and keeps that graph, callbacks and arguments alive until finish succeeds.
 * Apply/undo return zero or a negative errno, return normally, and publish their
 * partial progress before returning. Undo must resume its own completed prefix
 * after failure. A completed inverse stays recorded while code restoration is
 * pending, including after a lost selection reply: retry never invokes it again.
 * Commit stays closed from the first rollback attempt until recovery finishes.
 * No effects are inferred from a syscall result or code change.
 * An active journal belongs to its creating task. Fork copies descriptors and
 * this record,but does not transfer the right to undo shared object effects.
 * A copied active journal refuses EXDEV before selecting or invoking callbacks.
 * Keep the creating task alive and callers in its PID namespace until finish.
 * Its TID is not a durable identity
 * or an ownership-transfer protocol. Children may exit with their inherited
 * leases;normal kernel cleanup releases them without replaying this inverse.
 * This journal is not durable and does not recover from task/process death.
 */
struct rt_task_view_effect_trial {
 struct rt_task_view_owner *owner;
 int (*undo)(void *);
 void *argument;
 int active,applied,undone,task_id;
};
#define RT_TASK_VIEW_EFFECT_TRIAL_INITIALIZER {0,0,0,0,0,0,0}
static inline int rt_task_view_effect_begin(struct rt_task_view_effect_trial *trial,
 struct rt_task_view_owner *owner,struct bpf_object *manager,int candidate,
 int (*apply)(void *),int (*undo)(void *),void *argument)
{
 long task=syscall(SYS_gettid);if(task<0)return -errno;
 if(trial->active)return trial->task_id==task?-EBUSY:-EXDEV;
 if(!apply||!undo)return -EINVAL;
 if(owner->active)return -EBUSY;
 int rc=rt_task_view_trial_begin(owner,manager,candidate);
 if(!owner->active)return rc; /* No dispatch and no effects to recover. */
 trial->owner=owner;trial->undo=undo;trial->argument=argument;
 trial->active=1;trial->applied=0;trial->undone=1;trial->task_id=task;
 if(rc)return rc; /* Lost selection reply: retain the code journal only. */
 trial->undone=0; /* Arm inverse before apply can publish any effect. */
 rc=apply(argument);if(rc)return rc;
 trial->applied=1;return 0;
}
static inline int rt_task_view_effect_finish(struct rt_task_view_effect_trial *trial,
 struct bpf_object *manager,int keep)
{
 if(!trial->active)return -EINVAL;
 long task=syscall(SYS_gettid);if(task<0)return -errno;
 if(trial->task_id!=task)return -EXDEV;
 if(keep&&!trial->applied)return -EOWNERDEAD;
 if(!keep){
  /* Any rollback attempt irrevocably closes commit, including partial undo. */
  trial->applied=0;trial->owner->published=0;
  if(!trial->undone){int rc=trial->undo(trial->argument);if(rc)return rc;trial->undone=1;}
 }
 int rc=rt_task_view_trial_finish(trial->owner,manager,keep);if(rc)return rc;
 trial->owner=0;trial->undo=0;trial->argument=0;
 trial->active=trial->applied=trial->undone=trial->task_id=0;return 0;
}
#endif
