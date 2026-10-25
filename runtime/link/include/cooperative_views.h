/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_COOPERATIVE_VIEWS_H
#define RT_COOPERATIVE_VIEWS_H
#include <stdlib.h>
#include <limits.h>
#ifndef RT_TASK_EXPORTS
#define RT_TASK_EXPORTS 32
#endif
#include "../../../experiments/rt-live/task_view_trial.h"
#include "view_channel.h"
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
 int channel; /* Stored fd + 1, so a zero-initialized record has no channel. */
 int acknowledgement,producer;
};
/* A mismatched request layout would make map_update read beyond the caller's
 * request object. Check the actual ELF map value before any BPF dispatch. */
static inline int rt_cooperative_manager_shape(struct bpf_object *manager)
{
 struct bpf_map *map=bpf_object__find_map_by_name(manager,"task_requests");
 return map&&bpf_map__value_size(map)==sizeof(struct rt_task_request)?0:-EPROTOTYPE;
}
static inline int rt_cooperative_load_manager(const char *path,struct bpf_object **result)
{
 struct bpf_object *manager=bpf_object__open_file(path,NULL);
 int error=libbpf_get_error(manager);if(error)return error;
 error=rt_cooperative_manager_shape(manager);
 struct bpf_program *program;
 if(!error){
  bpf_object__for_each_program(program,manager)bpf_program__set_flags(program,BPF_F_SLEEPABLE);
  error=bpf_object__load(manager);
 }
 if(error){bpf_object__close(manager);return error;}
 *result=manager;return 0;
}
/* Failed preparation keeps the handoff descriptors and their flags intact,
 * and leaves the caller's zero record reusable. Parse and load into temporary
 * state; none of those resources belongs to the owner until init succeeds. */
static inline int rt_cooperative_open(struct rt_cooperative_views *state,const char *manager_path)
{
 if(state->manager||state->descriptors||state->owner.initialized)return -EBUSY;
 const char *text=getenv("RT_WORKLOAD_VIEW_FDS");
 if(!text||!*text)return -ENOENT;
 struct rt_cooperative_views prepared={.owner=RT_TASK_VIEW_OWNER_INITIALIZER};
 struct rt_open_descriptor {int fd,flags;};
 struct rt_open_descriptor *handoff=NULL;
 unsigned changed=0,total=0;int error=0;
 const char *channel=getenv("RT_WORKLOAD_VIEW_CHANNEL");
 const char *p=text;
 do {
  char *end;errno=0;long fd=strtol(p,&end,10);
  if(errno||end==p||fd < -1||fd>INT_MAX||(*end&&*end!=',')){error=-EINVAL;goto fail;}
  int *next=realloc(prepared.descriptors,(prepared.count+1)*sizeof(int));
  if(!next){error=-ENOMEM;goto fail;}
  prepared.descriptors=next;prepared.descriptors[prepared.count++]=fd;
  if(!*end)break;p=end+1;
  if(!*p){error=-EINVAL;goto fail;}
 }while(1);
 if(channel){
  int *slots[]={&prepared.channel,&prepared.acknowledgement,&prepared.producer};const char *p=channel;
  for(unsigned i=0;i<3;++i){
   char *end;errno=0;long fd=strtol(p,&end,10);
   if(errno||end==p||fd<0||fd>=INT_MAX||(i<2?*end!=',':*end!=0)){error=-EINVAL;goto fail;}
   *slots[i]=fd+1;p=end+1;
  }
 }
 total=prepared.count+(channel?3:0);
 handoff=calloc(total,sizeof(*handoff));if(!handoff){error=-ENOMEM;goto fail;}
 for(unsigned i=0;i<total;++i){
  int fd=i<prepared.count?prepared.descriptors[i]:
   i==prepared.count?prepared.channel-1:i==prepared.count+1?prepared.acknowledgement-1:prepared.producer-1;
  int flags=fd<0?0:fcntl(fd,F_GETFD);
  if(flags<0){error=-errno;goto fail;}
  handoff[i]=(struct rt_open_descriptor){fd,flags};
 }
 error=rt_cooperative_load_manager(manager_path,&prepared.manager);if(error)goto fail;
 for(;changed<total;++changed){
  if(handoff[changed].fd>=0&&fcntl(handoff[changed].fd,F_SETFD,handoff[changed].flags|FD_CLOEXEC)){
   error=-errno;goto fail;
  }
 }
 error=rt_task_view_owner_init(&prepared.owner,prepared.manager);if(error)goto fail;
 /* Publish the private temporary exactly once. No caller could use it while
  * preparation was in progress; its final owner address is now stable. */
 free(handoff);*state=prepared;state->owner.record=&state->owner;return 0;
fail:
 /* All original flags were captured before the first mutation, including
  * aliased slots. A failed open never closes a borrowed handoff descriptor. */
 for(unsigned i=0;i<changed;++i)if(handoff[i].fd>=0)fcntl(handoff[i].fd,F_SETFD,handoff[i].flags);
 if(prepared.manager)bpf_object__close(prepared.manager);
 free(handoff);free(prepared.descriptors);return error;
}
static inline int rt_cooperative_begin(struct rt_cooperative_views *state,unsigned index)
{
 if(index>=state->count)return -EINVAL;
 return rt_task_view_trial_begin(&state->owner,state->manager,state->descriptors[index]);
}
/* Retire an offered capability, not a task selection. Selected/current and
 * previous-trial pins are independent duplicates, and forked tasks hold their
 * own kernel view leases. They remain valid until normal restoration/drain.
 * Keep the slot as an invalid tombstone: reusing its index must not silently
 * select native (-1), including after a failed close. Aliased offered slots
 * share one fd; only the last retires it. No component-call work is added. */
static inline int rt_cooperative_retire(struct rt_cooperative_views *state,unsigned index)
{
 int error=rt_task_view_owner_check(&state->owner);if(error)return error;
 if(index>=state->count)return -EINVAL;
 int descriptor=state->descriptors[index];if(descriptor < -1)return -EBADF;
 state->descriptors[index]=-2;
 if(descriptor < 0)return 0;
 for(unsigned i=0;i<state->count;++i)if(state->descriptors[i]==descriptor)return 0;
 return close(descriptor)?-errno:0;
}
static inline int rt_cooperative_finish(struct rt_cooperative_views *state,int keep)
{return rt_task_view_trial_finish(&state->owner,state->manager,keep);}
/* Recover an unacknowledged begin/rollback/close with a fresh cold transport.
 * The worker pauses application batches while selection is uncertain.
 * Loading the cold transport can itself issue ordinary syscalls; both pinned
 * versions must remain compatible with those calls, as during trial setup.
 * Failed preparation/restoration keeps the old manager and BOTH graph leases;
 * success restores the pre-trial selection and keeps the owner reusable.
 * No completed component effect is inverted. */
static inline int rt_cooperative_recover(struct rt_cooperative_views *state,const char *manager_path)
{
 int error=rt_task_view_owner_check(&state->owner);if(error)return error;
 if(!state->owner.active||state->owner.published)return -EINVAL;
 struct bpf_object *manager=NULL;
 error=rt_cooperative_load_manager(manager_path,&manager);if(error)return error;
 error=rt_task_view_trial_finish(&state->owner,manager,0);
 if(error){bpf_object__close(manager);return error;}
 bpf_object__close(state->manager);state->manager=manager;return 0;
}
/* Receive at the worker's idle boundary. The existing selection and journal
 * stay untouched. Acknowledgement confirms ownership only; begin/finish perform
 * the later switch. On a lost acknowledgement, the appended lease stays owned
 * until close, even though the producer cannot know whether delivery completed. */
static inline int rt_cooperative_receive(struct rt_cooperative_views *state,unsigned *index)
{
 int error=rt_task_view_owner_check(&state->owner);if(error)return error;
 if(state->owner.active)return -EBUSY;
 if(!state->channel)return -ENOTCONN;
 int *next=realloc(state->descriptors,(state->count+1)*sizeof(int));
 if(!next)return -ENOMEM;
 state->descriptors=next;int descriptor=-1;
 error=rt_view_receive(state->channel-1,state->producer-1,&descriptor);
 struct rt_view_ack ack={error,state->count};
 if(!error){*index=state->count;state->descriptors[state->count++]=descriptor;}
 int sent=rt_view_write(state->acknowledgement-1,&ack,sizeof(ack));
 return error?error:sent;
}
/* Cold outgoing lease. A copied record refuses before touching its FD.
 * Begin duplicates the source before sending its number over the private pipe.
 * Even a lost/error acknowledgement retains that pin: it can be released only
 * after a valid reply or after the caller has drained the receiving task.
 * Zero-initialize;serialize each channel and never reuse an uncertain channel.
 * The private record stays at its begin address until release. Rebuild clients
 * and initialize fresh records; this is not a movable/persistent wire layout. */
struct rt_cooperative_transfer {
 int descriptor,owner;
 const struct rt_cooperative_transfer *record;
};
static inline int rt_cooperative_transfer_check(const struct rt_cooperative_transfer *transfer)
{
 if(!transfer->owner)return -EINVAL;
 if(transfer->owner!=syscall(SYS_gettid)||transfer->record!=transfer)return -EXDEV;
 return 0;
}
static inline int rt_cooperative_delegate_begin(struct rt_cooperative_views *state,unsigned index,int channel,struct rt_cooperative_transfer *transfer)
{
 int error=rt_task_view_owner_check(&state->owner);if(error)return error;
 if(state->owner.active||transfer->owner)return -EBUSY;
 if(index>=state->count)return -EINVAL;
 int source=state->descriptors[index];if(source < -1)return -EBADF;
 int descriptor=source<0?-1:fcntl(source,F_DUPFD_CLOEXEC,0);if(source>=0&&descriptor<0)return -errno;
 *transfer=(struct rt_cooperative_transfer){descriptor,state->owner.initialized,transfer};
 return rt_view_send(channel,descriptor);
}
static inline int rt_cooperative_delegate_release(struct rt_cooperative_transfer *transfer)
{
 int access=rt_cooperative_transfer_check(transfer);if(access)return access;
 int fd=transfer->descriptor;*transfer=(struct rt_cooperative_transfer){0};
 return fd>=0&&close(fd)?-errno:0;
}
static inline int rt_cooperative_delegate_finish(struct rt_cooperative_transfer *transfer,int channel,unsigned expected_index)
{
 int access=rt_cooperative_transfer_check(transfer);if(access)return access;
 struct rt_view_ack ack={0};ssize_t size;
 do{size=read(channel,&ack,sizeof(ack));}while(size<0&&errno==EINTR);
 if(size<0)return -errno;
 if(size!=sizeof(ack)||ack.error>0||(!ack.error&&ack.index!=expected_index))return -EPROTO;
 int error=rt_cooperative_delegate_release(transfer);return ack.error?ack.error:error;
}
/* Receipt does not select or assert compatibility. The ordinary begin call
 * checks the immutable kernel view. A lost acknowledgement keeps the appended
 * receiver lease as well as the sender's outstanding lease. */
static inline int rt_cooperative_import(struct rt_cooperative_views *state,int channel,int acknowledgement,int producer,unsigned *index)
{
 int error=rt_task_view_owner_check(&state->owner);if(error)return error;
 if(state->owner.active)return -EBUSY;
 if(!index)return -EINVAL;
 int *next=realloc(state->descriptors,(state->count+1)*sizeof(int));if(!next)return -ENOMEM;
 state->descriptors=next;int descriptor=-1;
 error=rt_view_receive(channel,producer,&descriptor);
 struct rt_view_ack ack={error,state->count};
 if(!error){*index=state->count;state->descriptors[state->count++]=descriptor;}
 int sent=rt_view_write(acknowledgement,&ack,sizeof(ack));return error?error:sent;
}
static inline int rt_cooperative_close(struct rt_cooperative_views *state)
{
 int error=state->owner.initialized?rt_task_view_owner_close(&state->owner,state->manager):0;
 if(error)return error;
 if(state->manager)bpf_object__close(state->manager);
 if(state->channel)close(state->channel-1);
 if(state->acknowledgement)close(state->acknowledgement-1);
 if(state->producer)close(state->producer-1);
 /* Fork gave this worker its own descriptor table. Native selections (-1)
  * own no fd; repeated capability entries may name the same inherited fd. */
 for(unsigned i=0;i<state->count;++i)if(state->descriptors[i]>=0){
  int seen=0;for(unsigned j=0;j<i;++j)seen|=state->descriptors[i]==state->descriptors[j];
  if(!seen)close(state->descriptors[i]);
 }
 free(state->descriptors);*state=(struct rt_cooperative_views){0};return 0;
}
#endif
