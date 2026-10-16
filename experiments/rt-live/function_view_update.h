/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_UPDATE_H
#define RT_FUNCTION_VIEW_UPDATE_H
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/syscall.h>
#include <unistd.h>
/* One owner per selected slot in a process's private descriptor table, after
 * rt_function_view_enter and before creating threads. All cooperating writers
 * use this owner. Object constructors can share it with function_view_create.h.
 * Do not close/replace its selected slot outside this API or
 * fork/exec during an update. Ordinary calls never take this mutex.
 *
 * apply runs with the new selection and serializes any existing-object update
 * using that object's own locking. It returns a nonnegative result, or -1 and
 * errno without changing the old object bindings. On failure the old selector
 * is restored. New objects keep the operations they acquired at creation; this
 * is not an atomic switch of arbitrary objects or suspended kernel stacks.
 * The callback must not throw. Cancellation is deferred until after unlock.
 */
struct rt_function_view_process {
 pthread_mutex_t update_lock;
 int selected;
};
#define RT_FUNCTION_VIEW_PROCESS_INITIALIZER(fd) { PTHREAD_MUTEX_INITIALIZER, fd }
static inline int rt_function_view_lock(struct rt_function_view_process *process,
 int *previous_cancel)
{
 int error=pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,previous_cancel);
 if(error){errno=error;return -1;}
 error=pthread_mutex_lock(&process->update_lock);
 if(error){pthread_setcancelstate(*previous_cancel,0);errno=error;return -1;}
 return 0;
}
static inline void rt_function_view_unlock(struct rt_function_view_process *process,
 int previous_cancel)
{
 int error=errno;
 pthread_mutex_unlock(&process->update_lock);
 pthread_setcancelstate(previous_cancel,0);
 errno=error;
}
/* prepare runs under the same writer lock as apply. It may inspect selected
 * and must return a newly owned descriptor, or -1 with errno, without changing
 * the selector or object bindings. The update closes its returned descriptor.
 * Keeping derivation here prevents updates to separate exports from deriving
 * two replacement views from the same stale base. */
static inline int rt_function_view_update_prepared(struct rt_function_view_process *process,
 int (*prepare)(int selected,void *), void *preparation,
 int (*apply)(void *), void *argument)
{
 int previous_cancel, error, saved=-1, incoming=-1, flags, result=-1;
 if(rt_function_view_lock(process,&previous_cancel))return -1;
 flags=fcntl(process->selected,F_GETFD);
 if(flags<0)goto done;
 /* Pin the source before allocating the backup: a closed source number must
  * not become valid merely because the backup reused that descriptor. */
 incoming=prepare(process->selected,preparation);
 if(incoming<0)goto done;
 saved=fcntl(process->selected,F_DUPFD_CLOEXEC,0);
 if(saved<0)goto done;
 if(dup2(incoming,process->selected)<0)goto done;
 result=apply(argument);
 if(result<0){
  error=errno;
  if(syscall(SYS_dup3,saved,process->selected,(flags&FD_CLOEXEC)?O_CLOEXEC:0)<0)goto done;
  errno=error;
 }
done:
 error=errno;
 if(saved>=0)close(saved);
 if(incoming>=0)close(incoming);
 errno=error;
 rt_function_view_unlock(process,previous_cancel);
 return result;
}
static inline int rt_function_view_duplicate_source(int selected,void *argument)
{(void)selected;return fcntl(*(const int *)argument,F_DUPFD_CLOEXEC,0);}
static inline int rt_function_view_update(struct rt_function_view_process *process,
 int source, int (*apply)(void *), void *argument)
{return rt_function_view_update_prepared(process,rt_function_view_duplicate_source,
 &source,apply,argument);}
#endif
