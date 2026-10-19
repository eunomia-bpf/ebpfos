/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_COOPERATIVE_VIEWS_H
#define RT_COOPERATIVE_VIEWS_H
#include <stdlib.h>
#include <limits.h>
#ifndef RT_TASK_EXPORTS
#define RT_TASK_EXPORTS 32
#endif
#include "../../experiments/rt-live/task_view_trial.h"
/* One owner and manager per calling worker. The application chooses an idle
 * batch boundary: no signal-handler switches, concurrent writers or inherited
 * owner reuse. This API runs only on that cold path, never a component call.
 * Initialize the record to zero. A successful open consumes this fd handoff;
 * close releases it. Reopening requires a new handoff.
 * The named service transfers already checked immutable view capabilities;
 * the worker neither guesses function addresses nor opens unchecked graphs. */
struct rt_cooperative_views {
 struct bpf_object *manager;
 struct rt_task_view_owner owner;
 int *descriptors;
 unsigned count;
};
/* A mismatched request layout would make map_update read beyond the caller's
 * request object. Check the actual ELF map value before any BPF dispatch. */
static inline int rt_cooperative_manager_shape(struct bpf_object *manager)
{
 struct bpf_map *map=bpf_object__find_map_by_name(manager,"task_requests");
 return map&&bpf_map__value_size(map)==sizeof(struct rt_task_request)?0:-EPROTOTYPE;
}
static inline int rt_cooperative_open(struct rt_cooperative_views *state,const char *manager_path)
{
 if(state->manager||state->descriptors||state->owner.initialized)return -EBUSY;
 const char *text=getenv("RT_WORKLOAD_VIEW_FDS");
 *state=(struct rt_cooperative_views){.owner=RT_TASK_VIEW_OWNER_INITIALIZER};
 if(!text||!*text)return -ENOENT;
 const char *p=text;
 do {
  char *end;errno=0;long fd=strtol(p,&end,10);
  if(errno||end==p||fd < -1||fd>INT_MAX||(*end&&*end!=','))return -EINVAL;
  int *next=realloc(state->descriptors,(state->count+1)*sizeof(int));
  if(!next)return -ENOMEM;
  state->descriptors=next;state->descriptors[state->count++]=fd;
  if(fd>=0){int flags=fcntl(fd,F_GETFD);if(flags<0||fcntl(fd,F_SETFD,flags|FD_CLOEXEC))return -errno;}
  if(!*end)break;p=end+1;
  if(!*p)return -EINVAL;
 }while(1);
 state->manager=bpf_object__open_file(manager_path,NULL);
 int error=libbpf_get_error(state->manager);
 if(error){state->manager=NULL;return error;}
 error=rt_cooperative_manager_shape(state->manager);if(error)return error;
 struct bpf_program *program;
 bpf_object__for_each_program(program,state->manager)bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 error=bpf_object__load(state->manager);
 if(!error)error=rt_task_view_owner_init(&state->owner,state->manager);
 return error;
}
static inline int rt_cooperative_begin(struct rt_cooperative_views *state,unsigned index)
{
 if(index>=state->count)return -EINVAL;
 return rt_task_view_trial_begin(&state->owner,state->manager,state->descriptors[index]);
}
static inline int rt_cooperative_finish(struct rt_cooperative_views *state,int keep)
{return rt_task_view_trial_finish(&state->owner,state->manager,keep);}
static inline int rt_cooperative_close(struct rt_cooperative_views *state)
{
 int error=state->owner.initialized?rt_task_view_owner_close(&state->owner,state->manager):0;
 if(error)return error;
 if(state->manager)bpf_object__close(state->manager);
 /* Fork gave this worker its own descriptor table. Native selections (-1)
  * own no fd; repeated capability entries may name the same inherited fd. */
 for(unsigned i=0;i<state->count;++i)if(state->descriptors[i]>=0){
  int seen=0;for(unsigned j=0;j<i;++j)seen|=state->descriptors[i]==state->descriptors[j];
  if(!seen)close(state->descriptors[i]);
 }
 free(state->descriptors);*state=(struct rt_cooperative_views){0};return 0;
}
#endif
