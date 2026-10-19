/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_VIEW_TRIAL_H
#define RT_TASK_VIEW_TRIAL_H
#include <fcntl.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "task_views_client.h"
/* Cold native bootstrap ownership for the CALLING task's selection. One private
 * owner per task; never share its bookkeeping across tasks. Initialize
 * under native selection, then use only this owner to change that task's view.
 * The caller serializes operations, keeps the manager alive, and excludes
 * asynchronous cancellation, signal-handler writers, fork/exec and nonlocal
 * exits during an operation. Ordinary component calls never consult this state.
 * Owned descriptors must not be closed/replaced outside this API.
 * The existing initialized word is zero or the creating TID. A copied owner
 * refuses EXDEV before selection or descriptor release, including CLONE_FILES
 * children whose descriptor table still belongs to the parent. Keep the creator
 * alive and callers in its PID namespace;this is not durable identity/transfer.
 * Rebuild clients and initialize fresh records;do not reuse an old live boolean
 * initialized record with this implementation. Keep the initialized record at
 * its init address: same-thread copies do not own its journal or descriptors.
 * Rebuild clients and initialize fresh records for this private layout.
 *
 * A trial pins the previous graph independently of producer fds and the task's
 * new selection. Failed restoration keeps BOTH leases and the pending trial;
 * retry with a usable manager. An error after dispatch can leave the actual
 * selection uncertain: the journal is armed BEFORE dispatch and commit refuses
 * until a successful begin. Close is a trial to native selection too: a failed
 * close retains the old graph and requires rollback before retrying close.
 * A failed rollback also requires explicit recovery,
 * even if the request failed before execution. Commit discards the backup. Neither operation
 * infers compatibility or undoes effects of calls made during the trial. */
struct rt_task_view_owner {
 int current,previous,active,initialized,published;
 const struct rt_task_view_owner *record;
};
/* Cold operations only;ordinary component calls never read this identity. */
static inline int rt_task_view_owner_check(const struct rt_task_view_owner *owner)
{
 if(!owner->initialized)return -EINVAL;
 long task=syscall(SYS_gettid);if(task<0)return -errno;
 return owner->initialized==task&&owner->record==owner?0:-EXDEV;
}
#define RT_TASK_VIEW_OWNER_INITIALIZER {-1,-1,0,0,0,NULL}
static inline int rt_task_view_owner_init(struct rt_task_view_owner *owner,
 struct bpf_object *manager)
{
 long task=syscall(SYS_gettid);if(task<0)return -errno;
 if(owner->initialized)return owner->initialized==task&&owner->record==owner?-EBUSY:-EXDEV;
 int rc=rt_task_view_select(manager,-1);if(rc)return rc;
 owner->current=owner->previous=-1;owner->active=owner->published=0;owner->initialized=task;owner->record=owner;
 return 0;
}
static inline int rt_task_view_trial_begin(struct rt_task_view_owner *owner,
 struct bpf_object *manager,int candidate)
{
 int access=rt_task_view_owner_check(owner);if(access)return access;
 if(owner->active)return -EBUSY;
 if(candidate < -1)return -EBADF;
 /* Pin the incoming fd before any other allocation can reuse a closed number.
  * The previous fd is already privately owned; no backup allocation is needed. */
 int incoming=candidate<0?-1:fcntl(candidate,F_DUPFD_CLOEXEC,0);
 if(candidate>=0&&incoming<0)return -errno;
 owner->previous=owner->current;owner->current=incoming;owner->active=1;owner->published=0;
 int rc=rt_task_view_select(manager,incoming);if(rc)return rc;
 owner->published=1;
 return 0;
}
static inline int rt_task_view_trial_finish(struct rt_task_view_owner *owner,
 struct bpf_object *manager,int keep)
{
 int access=rt_task_view_owner_check(owner);if(access)return access;
 if(!owner->active)return -EINVAL;
 if(keep&&!owner->published)return -EOWNERDEAD;
 if(!keep){
  owner->published=0;
  int rc=rt_task_view_select(manager,owner->previous);if(rc)return rc;
  if(owner->current>=0)close(owner->current);
  owner->current=owner->previous;
 }else if(owner->previous>=0)close(owner->previous);
 owner->previous=-1;owner->active=owner->published=0;return 0;
}
static inline int rt_task_view_owner_choose(struct rt_task_view_owner *owner,
 struct bpf_object *manager,int candidate)
{
 int rc=rt_task_view_trial_begin(owner,manager,candidate);
 return rc?rc:rt_task_view_trial_finish(owner,manager,1);
}
static inline int rt_task_view_owner_close(struct rt_task_view_owner *owner,
 struct bpf_object *manager)
{
 int access=rt_task_view_owner_check(owner);if(access)return access;
 if(owner->active)return -EBUSY;
 /* A failed reply can follow a successful selection. Keep the old lease and
  * a pending journal until native selection is acknowledged or rolled back. */
 int rc=rt_task_view_trial_begin(owner,manager,-1);if(rc)return rc;
 rc=rt_task_view_trial_finish(owner,manager,1);if(rc)return rc;
 owner->initialized=0;owner->record=NULL;return 0;
}
#endif
