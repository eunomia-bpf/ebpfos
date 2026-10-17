/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_UPDATE_H
#define RT_FUNCTION_VIEW_UPDATE_H
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/syscall.h>
#include <unistd.h>
/* Persistent cold-operation results belong to a surviving caller. A callback
 * still owns partial cleanup;delivery never closes or undoes a resource. */
struct rt_function_view_result {int value,error;};
#define RT_FUNCTION_VIEW_RESULT_DELIVERY 1
#define RT_FUNCTION_VIEW_UPDATE_RESULT_DELIVERY 1
/* One owner per selected slot in a process's private descriptor table, after
 * rt_function_view_enter and before creating threads. All cooperating writers
 * use this owner. Object constructors can share it with function_view_create.h.
 * Do not close/replace its selected slot or owned recovery descriptor outside
 * this API, or fork/exec during an update or pending recovery. Ordinary calls
 * never take this mutex.
 *
 * apply runs with the new selection and serializes any existing-object update
 * using that object's own locking. It returns a nonnegative result, or -1 and
 * errno without changing the old object bindings. On failure the old selector
 * is restored. Both publication and restoration preserve the selected slot's
 * descriptor flags, including its close-on-exec policy. If restoration fails,
 * the owner retains the old view and blocks
 * constructors/updates with EOWNERDEAD until rt_function_view_recover succeeds.
 * The failed update reports the restore errno; apply_error and restore_error
 * preserve both failures. New objects keep the operations acquired at creation; this
 * is not an atomic switch of arbitrary objects or suspended kernel stacks.
 * The callback must not throw. Cancellation is deferred until after unlock;
 * a pending inverse is retained before cancellation is enabled again. Recovery
 * arguments and object/code leases must therefore outlive the updating thread,
 * including cancellation before that thread observes its update result.
 */
struct rt_function_view_process {
 pthread_mutex_t update_lock;
 int selected;
 /* Cold recovery state owned by this API, protected by update_lock. */
 int recovery_fd, recovery_flags, apply_error, restore_error;
 /* An effect inverse may itself refuse after making progress. Keep its
  * borrowed argument alive until recovery completes; the inverse owns its
  * retry cursor and preserves already committed external observations. */
 int (*recover_effect)(void *);
 void *recover_argument;
 int effect_error;
};
#define RT_FUNCTION_VIEW_RECOVERY 1
#define RT_FUNCTION_VIEW_EFFECT_RECOVERY 1
#define RT_FUNCTION_VIEW_PROCESS_INITIALIZER(fd) { PTHREAD_MUTEX_INITIALIZER, fd, -1, 0, 0, 0, 0, 0, 0 }
/* Restore through deferred mode. The measured libc can unwind directly from
 * setcancelstate with a stale thread result for pending asynchronous cancellation.
 * The type transition restores the caller's mode and performs that cancellation
 * through the path which sets its result. */
static inline void rt_function_view_restore_cancel(int previous_cancel)
{
 int previous_type;
 pthread_setcanceltype(PTHREAD_CANCEL_DEFERRED,&previous_type);
 pthread_setcancelstate(previous_cancel,0);
 pthread_setcanceltype(previous_type,0);
}
static inline int rt_function_view_lock_owner(struct rt_function_view_process *process,
 int *previous_cancel)
{
 int error=pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,previous_cancel);
 if(error){errno=error;return -1;}
 error=pthread_mutex_lock(&process->update_lock);
 if(error){rt_function_view_restore_cancel(*previous_cancel);errno=error;return -1;}
 return 0;
}
static inline void rt_function_view_unlock(struct rt_function_view_process *process,
 int previous_cancel)
{
 int error=errno;
 pthread_mutex_unlock(&process->update_lock);
 rt_function_view_restore_cancel(previous_cancel);
 errno=error;
}
static inline int rt_function_view_lock(struct rt_function_view_process *process,
 int *previous_cancel)
{
 if(rt_function_view_lock_owner(process,previous_cancel))return -1;
 if(process->recovery_fd>=0 || process->recover_effect){
  errno=EOWNERDEAD;
  rt_function_view_unlock(process,*previous_cancel);
  return -1;
 }
 return 0;
}
/* Retry the retained effect inverse first, then restore the selector. Both
 * run under the same cold owner. An inverse refusal retains its callback,
 * argument and saved old graph; it must resume from its own completed cursor.
 * After inverse success only selector recovery can remain. Recovery never
 * reapplies the update. With neither pending operation it is an idempotent
 * no-op. The legacy API supplies no inverse and keeps its original contract. */
#define RT_FUNCTION_VIEW_RECOVERY_RESULT_DELIVERY 1
static inline int rt_function_view_recover_owned(struct rt_function_view_process *process,
 struct rt_function_view_result *delivery)
{
 int previous_cancel,result=0;
 if(rt_function_view_lock_owner(process,&previous_cancel))return -1;
 if(process->recover_effect){
  result=process->recover_effect(process->recover_argument);
  if(result<0){process->effect_error=errno;goto done;}
  process->recover_effect=0;
  process->recover_argument=0;
  process->effect_error=0;
  result=0;
 }
 if(process->recovery_fd>=0){
  if(syscall(SYS_dup3,process->recovery_fd,process->selected,
     (process->recovery_flags&FD_CLOEXEC)?O_CLOEXEC:0)<0){
   process->restore_error=errno;
   result=-1;
  }else{
   close(process->recovery_fd);
   process->recovery_fd=-1;
   process->recovery_flags=0;
   process->restore_error=0;
  }
 }
done:
 if(delivery){delivery->value=result;delivery->error=result<0?errno:0;}
 rt_function_view_unlock(process,previous_cancel);
 return result;
}
static inline int rt_function_view_recover(struct rt_function_view_process *process)
{return rt_function_view_recover_owned(process,0);}
/* The surviving owner learns this recovery attempt's result before cancellation
 * resumes. A failure leaves unfinished journal entries and any still-pending
 * inverse leases in the owner; success clears pending recovery, including an
 * already-idle owner's no-op.
 * Delivery does not retire the caller's context or undo committed effects.
 * Sink access and its lifetime follow the same contract as delivered updates;
 * a lock-acquisition failure leaves it unchanged. */
static inline int rt_function_view_recover_delivered(struct rt_function_view_process *process,
 struct rt_function_view_result *delivery)
{
 if(!delivery){errno=EINVAL;return -1;}
 return rt_function_view_recover_owned(process,delivery);
}
/* prepare runs under the same writer lock as apply. It may inspect selected
 * and must return a newly owned descriptor, or -1 with errno, without changing
 * the selector or object bindings. The update closes its returned descriptor.
 * Keeping derivation here prevents updates to separate exports from deriving
 * two replacement views from the same stale base. */
struct rt_function_view_interruption {
 struct rt_function_view_process *process;
 struct rt_function_view_result *delivery;
 int previous_type;
};
static inline void rt_function_view_interrupted(void *argument)
{
 struct rt_function_view_interruption *c=(struct rt_function_view_interruption *)argument;
 /* The journal already owns the backup and inverse. Defer potentially
  * sleeping/refusing cleanup to a surviving caller's explicit recovery. */
 pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,0);
 c->process->apply_error=ECANCELED;
 if(c->delivery){c->delivery->value=-1;c->delivery->error=ECANCELED;}
 pthread_mutex_unlock(&c->process->update_lock);
 pthread_setcanceltype(c->previous_type,0);
}
static inline int rt_function_view_apply_interruptible(struct rt_function_view_process *process,
 int (*apply)(void *),void *argument,struct rt_function_view_result *delivery,
 int previous_cancel)
{
 struct rt_function_view_interruption c={process,delivery,0};
 int result,error,rc=pthread_setcanceltype(PTHREAD_CANCEL_DEFERRED,&c.previous_type);
 if(rc){errno=rc;return -1;}
 pthread_cleanup_push(rt_function_view_interrupted,&c);
 pthread_setcancelstate(previous_cancel,0);
 result=apply(argument);
 error=errno;
 pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,0);
 pthread_cleanup_pop(0);
 pthread_setcanceltype(c.previous_type,0);
 errno=error;
 return result;
}
static inline int rt_function_view_update_owned_mode(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *), void *preparation,
 int (*apply)(void *), int (*inverse)(void *), void *argument,
 struct rt_function_view_result *delivery,int interruptible)
{
 int previous_cancel, error, saved=-1, incoming=-1, flags, result=-1;
 if(rt_function_view_lock_owner(process,&previous_cancel))return -1;
 if(process->recovery_fd>=0 || process->recover_effect){errno=EOWNERDEAD;goto done;}
 process->apply_error=process->restore_error=process->effect_error=0;
 flags=fcntl(process->selected,F_GETFD);
 if(flags<0)goto done;
 /* Pin the source before allocating the backup: a closed source number must
  * not become valid merely because the backup reused that descriptor. */
 incoming=prepare(process->selected,preparation);
 if(incoming<0)goto done;
 saved=fcntl(process->selected,F_DUPFD_CLOEXEC,0);
 if(saved<0)goto done;
 if(syscall(SYS_dup3,incoming,process->selected,(flags&FD_CLOEXEC)?O_CLOEXEC:0)<0)goto done;
 if(interruptible){
  /* Finish publication and transfer every descriptor before apply can unwind.
   * Its original representation/cursor and argument must survive this thread. */
  close(incoming);incoming=-1;
  process->recover_effect=inverse;
  process->recover_argument=argument;
  process->recovery_fd=saved;
  process->recovery_flags=flags;
  saved=-1;
  result=rt_function_view_apply_interruptible(process,apply,argument,delivery,previous_cancel);
  /* A normal return is cancellation-disabled again. The original success or
   * failure path now owns the backup; no externally visible idle window exists. */
  saved=process->recovery_fd;
  process->recovery_fd=-1;process->recovery_flags=0;
  process->recover_effect=0;process->recover_argument=0;
 }else result=apply(argument);
 if(result<0){
  error=errno;
  process->apply_error=error;
  if(inverse && inverse(argument)<0){
   process->effect_error=errno;
   process->recover_effect=inverse;
   process->recover_argument=argument;
   process->recovery_fd=saved;
   process->recovery_flags=flags;
   saved=-1;
   goto done;
  }
  if(syscall(SYS_dup3,saved,process->selected,(flags&FD_CLOEXEC)?O_CLOEXEC:0)<0){
   process->restore_error=errno;
   process->recovery_fd=saved;
   process->recovery_flags=flags;
   saved=-1;
   goto done;
  }
  errno=error;
 }
done:
 error=errno;
 if(saved>=0)close(saved);
 if(incoming>=0)close(incoming);
 errno=error;
 if(delivery){delivery->value=result;delivery->error=result<0?error:0;}
 rt_function_view_unlock(process,previous_cancel);
 return result;
}
static inline int rt_function_view_update_owned_delivered(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *),void *preparation,
 int (*apply)(void *),int (*inverse)(void *),void *argument,
 struct rt_function_view_result *delivery)
{return rt_function_view_update_owned_mode(process,prepare,preparation,apply,inverse,argument,delivery,0);}
/* Opt-in interruptible apply. Preparation/publication/inverse keep the existing
 * non-exiting,cancellation-disabled contract. Apply runs with deferred cancellation
 * when its caller enabled cancellation; it must be safe at its cancellation
 * points and must not change cancellation mode,throw or longjmp. pthread_exit
 * and cancellation retain the already-published inverse/argument/old-view journal,
 * deliver ECANCELED and unlock. They do not run the inverse on the dying thread.
 * Constructors/updates refuse until explicit recovery. All journal/sink/object
 * leases belong to a surviving caller. Ordinary calls remain outside this owner. */
#define RT_FUNCTION_VIEW_INTERRUPTIBLE_APPLY 1
static inline int rt_function_view_update_effects_interruptible_prepared(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *),void *preparation,
 int (*apply)(void *),int (*inverse)(void *),void *argument,
 struct rt_function_view_result *delivery)
{
 if(!inverse || !delivery){errno=EINVAL;return -1;}
 return rt_function_view_update_owned_mode(process,prepare,preparation,apply,inverse,argument,delivery,1);
}
/* Return-only compatibility path:the caller owns cancellation-safe handoff of
 * a successful apply result. Use delivered storage when the caller thread may
 * disappear at owner unlock. Lock-acquisition failure leaves delivery alone;
 * every outcome after acquisition,including pending recovery,arrives under the
 * owner before cancellation resumes. The sink and returned-resource leases
 * must outlive the updating thread;the caller serializes access to the sink. */
static inline int rt_function_view_update_owned(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *),void *preparation,
 int (*apply)(void *),int (*inverse)(void *),void *argument)
{return rt_function_view_update_owned_delivered(process,prepare,preparation,apply,inverse,argument,0);}
static inline int rt_function_view_update_prepared_delivered(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *),void *preparation,
 int (*apply)(void *),void *argument,struct rt_function_view_result *delivery)
{
 if(!delivery){errno=EINVAL;return -1;}
 return rt_function_view_update_owned_delivered(process,prepare,preparation,apply,0,argument,delivery);
}
static inline int rt_function_view_update_effects_prepared_delivered(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *),void *preparation,
 int (*apply)(void *),int (*inverse)(void *),void *argument,struct rt_function_view_result *delivery)
{
 if(!delivery || !inverse){errno=EINVAL;return -1;}
 return rt_function_view_update_owned_delivered(process,prepare,preparation,apply,inverse,argument,delivery);
}
/* An optional source-specific effect inverse does not make arbitrary Linux
 * I/O transactional. apply/inverse serialize every affected object and layout
 * user through the object's own protocol. On failed apply the inverse runs
 * before old selection is restored. It preserves completed delivery/progress,
 * reverses only provisional effects and cleans partial preparation, including
 * the no-effect case. A refused inverse retains the old graph, candidate
 * selection and callback/argument, blocking constructors and updates until
 * recovery. The caller retains argument, object/storage leases and inverse
 * code for that entire interval. Neither callback may throw, fork/exec or
 * recursively acquire this owner. The legacy API still requires apply failure
 * to leave old object bindings unchanged and performs selector recovery only.
 * Owners are source-rebuilt: this does not migrate an allocated old owner. */
static inline int rt_function_view_update_prepared(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *), void *preparation,
 int (*apply)(void *), void *argument)
{return rt_function_view_update_owned(process,prepare,preparation,apply,0,argument);}
static inline int rt_function_view_update_effects_prepared(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *), void *preparation,
 int (*apply)(void *), int (*inverse)(void *), void *argument)
{
 if(!inverse){errno=EINVAL;return -1;}
 return rt_function_view_update_owned(process,prepare,preparation,apply,inverse,argument);
}
static inline int rt_function_view_duplicate_source(int selected,void *argument)
{(void)selected;return fcntl(*(const int *)argument,F_DUPFD_CLOEXEC,0);}
static inline int rt_function_view_update(struct rt_function_view_process *process,
 int source, int (*apply)(void *), void *argument)
{return rt_function_view_update_prepared(process,rt_function_view_duplicate_source,
 &source,apply,argument);}
static inline int rt_function_view_update_effects(struct rt_function_view_process *process,
 int source,int (*apply)(void *),int (*inverse)(void *),void *argument)
{return rt_function_view_update_effects_prepared(process,rt_function_view_duplicate_source,
 &source,apply,inverse,argument);}
static inline int rt_function_view_update_delivered(struct rt_function_view_process *process,
 int source,int (*apply)(void *),void *argument,struct rt_function_view_result *delivery)
{return rt_function_view_update_prepared_delivered(process,rt_function_view_duplicate_source,
 &source,apply,argument,delivery);}
static inline int rt_function_view_update_effects_delivered(struct rt_function_view_process *process,
 int source,int (*apply)(void *),int (*inverse)(void *),void *argument,struct rt_function_view_result *delivery)
{return rt_function_view_update_effects_prepared_delivered(process,rt_function_view_duplicate_source,
 &source,apply,inverse,argument,delivery);}
static inline int rt_function_view_update_effects_interruptible(struct rt_function_view_process *process,
 int source,int (*apply)(void *),int (*inverse)(void *),void *argument,
 struct rt_function_view_result *delivery)
{return rt_function_view_update_effects_interruptible_prepared(process,rt_function_view_duplicate_source,
 &source,apply,inverse,argument,delivery);}
#endif
