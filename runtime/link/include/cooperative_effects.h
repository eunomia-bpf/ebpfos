/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_COOPERATIVE_EFFECTS_H
#define RT_COOPERATIVE_EFFECTS_H
#include <sys/mman.h>
#include "cooperative_views.h"
/* Cold bootstrap resource journal, not automatic instrumentation of component
 * calls. One owner, idle boundary and no asynchronous cancellation, as for
 * cooperative_views. Zero-initialize the trial and supply storage before switching. Only fresh
 * fd duplicates and new mappings created here belong to this journal; never
 * close, unmap, replace or transfer them until finish succeeds. MAP_FIXED is
 * refused because replacing a pre-existing mapping has no inverse here.
 *
 * Abort releases mappings/fds in reverse creation order BEFORE restoring the
 * old code view. Completed inverses are tombstoned even if restoration fails;
 * both graph leases stay in the existing view journal until acknowledgement.
 * Retry abort after an inverse failure, recover after a transport failure.
 * Commit transfers resource ownership to the caller. Neither path reverses
 * file writes, shared offsets, SQL transactions, callbacks or other effects.
 * The component-call path and existing view-record layout are unchanged. */
enum rt_cooperative_resource_kind {RT_COOPERATIVE_RESOURCE_FD=1,RT_COOPERATIVE_RESOURCE_MAPPING};
struct rt_cooperative_resource {int kind,descriptor;void *address;size_t length;};
struct rt_cooperative_effect_trial {
 struct rt_cooperative_views *views;
 struct rt_cooperative_resource *records;
 unsigned count,capacity;
 int aborting;
};
static inline int rt_cooperative_effect_access(struct rt_cooperative_effect_trial *trial)
{
 if(!trial->views)return -EINVAL;
 int error=rt_task_view_owner_check(&trial->views->owner);if(error)return error;
 return trial->views->owner.active?0:-EINVAL;
}
static inline int rt_cooperative_effect_begin(struct rt_cooperative_effect_trial *trial,
 struct rt_cooperative_views *views,unsigned index,struct rt_cooperative_resource *records,unsigned capacity)
{
 int error=rt_task_view_owner_check(&views->owner);if(error)return error;
 if(trial->views)return -EBUSY;
 if(!records||!capacity)return -EINVAL;
 if(views->owner.active)return -EBUSY;
 *trial=(struct rt_cooperative_effect_trial){.views=views,.records=records,.capacity=capacity};
 error=rt_cooperative_begin(views,index);
 if(error){
  if(views->owner.active)trial->aborting=1;
  else *trial=(struct rt_cooperative_effect_trial){0};
 }
 return error;
}
static inline int rt_cooperative_effect_room(struct rt_cooperative_effect_trial *trial)
{
 int error=rt_cooperative_effect_access(trial);if(error)return error;
 if(trial->aborting||!trial->views->owner.published)return -EOWNERDEAD;
 return trial->count<trial->capacity?0:-ENOSPC;
}
static inline int rt_cooperative_effect_dup(struct rt_cooperative_effect_trial *trial,int source,int *result)
{
 int error=rt_cooperative_effect_room(trial);if(error)return error;
 if(!result)return -EINVAL;
 int descriptor=fcntl(source,F_DUPFD_CLOEXEC,0);if(descriptor<0)return -errno;
 trial->records[trial->count++]=(struct rt_cooperative_resource){.kind=RT_COOPERATIVE_RESOURCE_FD,.descriptor=descriptor};
 *result=descriptor;return 0;
}
static inline int rt_cooperative_effect_map(struct rt_cooperative_effect_trial *trial,
 void *hint,size_t length,int protection,int flags,int descriptor,off_t offset,void **result)
{
 int error=rt_cooperative_effect_room(trial);if(error)return error;
 if(!result||flags&MAP_FIXED)return -EINVAL;
 void *address=mmap(hint,length,protection,flags,descriptor,offset);if(address==MAP_FAILED)return -errno;
 trial->records[trial->count++]=(struct rt_cooperative_resource){.kind=RT_COOPERATIVE_RESOURCE_MAPPING,.address=address,.length=length};
 *result=address;return 0;
}
static inline int rt_cooperative_effect_unwind(struct rt_cooperative_effect_trial *trial)
{
 int error=rt_cooperative_effect_access(trial);if(error)return error;
 trial->aborting=1;
 while(trial->count){
  struct rt_cooperative_resource *record=&trial->records[trial->count-1];
  if(record->kind==RT_COOPERATIVE_RESOURCE_MAPPING){
   if(munmap(record->address,record->length))return -errno;
   --trial->count;record->kind=0;
  }else if(record->kind==RT_COOPERATIVE_RESOURCE_FD){
   /* On Linux close releases the fd even on EINTR. Never retry its number:
    * another allocation may already have reused it. EBADF owns no fd. */
   int descriptor=record->descriptor;--trial->count;record->kind=0;
   if(close(descriptor))return -errno;
  }else return -EINVAL;
 }
 return 0;
}
static inline int rt_cooperative_effect_finish(struct rt_cooperative_effect_trial *trial,int keep)
{
 int error=rt_cooperative_effect_access(trial);if(error)return error;
 if(keep&&trial->aborting)return -EOWNERDEAD;
 if(!keep){error=rt_cooperative_effect_unwind(trial);if(error)return error;}
 error=rt_cooperative_finish(trial->views,keep);if(error)return error;
 *trial=(struct rt_cooperative_effect_trial){0};return 0;
}
static inline int rt_cooperative_effect_recover(struct rt_cooperative_effect_trial *trial,const char *manager_path)
{
 int error=rt_cooperative_effect_access(trial);if(error)return error;
 if(!trial->aborting||trial->count)return -EBUSY;
 error=rt_cooperative_recover(trial->views,manager_path);if(error)return error;
 *trial=(struct rt_cooperative_effect_trial){0};return 0;
}
#endif
