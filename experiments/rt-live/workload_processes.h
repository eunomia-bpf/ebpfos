/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_WORKLOAD_PROCESSES_H
#define RT_WORKLOAD_PROCESSES_H
#include <cerrno>
#include <csignal>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>

/* Cold test-workload ownership, not a kernel-stack quiescence primitive.
 * Enable before forking the workload. Each draining owner must have no
 * unrelated children; independent supervisors must be reaped separately before
 * this drain. Reparented descendants retain the controller's program references
 * until waitpid reports ECHILD. Detached process groups are still children;
 * on cancellation they must terminate independently or the enclosing guest
 * times out without a successful retirement receipt. */
static inline int rt_workload_subreaper()
{
 return prctl(PR_SET_CHILD_SUBREAPER,1,0UL,0UL,0UL) ? -errno : 0;
}

struct RtWorkloadDrain {
 unsigned reaped=0,failed=0;
 int error=0;
 bool complete=false;
};

/* The leader has already been reaped. Cancelled group members may ignore
 * SIGTERM; finish cancellation before reclaiming their executable programs.
 * Normal completion waits for descendants instead of truncating their work.
 * The recorder takes (event,pid,raw_wait_status,error). */
template<class Record>
static RtWorkloadDrain rt_workload_drain(pid_t group,bool cancel,Record record)
{
 RtWorkloadDrain result;
 if(cancel && kill(-group,SIGKILL) && errno!=ESRCH){
  result.error=errno;record("signal-error",group,0,result.error);return result;
 }
 if(cancel)record("cancel-group",group,0,0);
 for(;;){
  int status=0;pid_t child=waitpid(-1,&status,0);
  if(child>0){
   ++result.reaped;
   result.failed+=!WIFEXITED(status)||WEXITSTATUS(status)!=0;
   record("descendant-reaped",child,status,0);continue;
  }
  if(errno==EINTR)continue;
  if(errno==ECHILD){result.complete=true;record("children-empty",0,0,0);return result;}
  result.error=errno;record("wait-error",0,0,result.error);return result;
 }
}
#endif
