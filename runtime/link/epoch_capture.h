/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_EPOCH_CAPTURE_H
#define RT_EPOCH_CAPTURE_H
#include "epoch_snapshot.h"
/* Descriptors and address arrays are private Native control storage. All
 * populations must enumerate before any data buffer is written. This checks
 * declared virtual spans; allocation validity/lifetime and other mappings of
 * the same memory remain source-adapter contracts.
 */
static inline int rt_epoch_capture_overlap(const void *a,__UINTPTR_TYPE__ bytes,
                                           const void *b,__UINTPTR_TYPE__ other)
{
 if(!bytes||!other)return 0;
 int error=rt_epoch_snapshot_span(a,bytes);if(error)return error;
 error=rt_epoch_snapshot_span(b,other);if(error)return error;
 __UINTPTR_TYPE__ x=(__UINTPTR_TYPE__)a,y=(__UINTPTR_TYPE__)b;
 return (x<=y?y-x<bytes:x-y<other)?-17:0;
}
static inline int rt_epoch_snapshot_enumerate(struct rt_epoch_snapshot *s,void *frame,unsigned int bytes)
{
 s->ready=0;s->count=0;s->enumerated=0;s->captured=0;s->frame=frame;s->frame_bytes=bytes;
 int error=rt_epoch_snapshot_frame(s,bytes);if(error)return error;
 unsigned int storage=rt_epoch_snapshot_storage_bytes(s),target=rt_epoch_snapshot_target_bytes(s);
 if(storage<s->record_bytes||storage<target||s->capacity>(~0U-sizeof(struct rt_epoch_population_header))/storage||
    s->capacity>(~0U-sizeof(struct rt_epoch_population_header))/target)return -22;
 if(s->capacity&&(!s->targets||!s->backup))return -22;
 if(s->preserved_count&&!s->preserved)return -22;
 unsigned int end=0;
 for(unsigned int i=0;i<s->preserved_count;++i){
  const struct rt_epoch_range *p=&s->preserved[i];
  if(!p->bytes||p->offset<end||p->offset>s->record_bytes||p->bytes>s->record_bytes-p->offset||
     p->offset>target||p->bytes>target-p->offset)return -22;
  end=p->offset+p->bytes;
 }
 return 0;
}
static inline int rt_epoch_snapshot_enumerate_add(struct rt_epoch_snapshot *s,void *payload)
{
 if(s->ready||s->enumerated||!s->targets)return -22;
 if(s->count>=s->capacity)return -7;
 int error=rt_epoch_snapshot_span(payload,rt_epoch_snapshot_storage_bytes(s));if(error)return error;
 error=rt_epoch_snapshot_overlaps(s,payload,rt_epoch_snapshot_storage_bytes(s));if(error)return error;
 s->targets[s->count++]=payload;return 0;
}
static inline void rt_epoch_snapshot_enumerate_finish(struct rt_epoch_snapshot *s)
{s->enumerated=1;}
/* Check a writable data buffer against every payload and private control span.
 * Zero-capacity data arrays have no span; the source frame still has a header.
 */
static inline int rt_epoch_capture_buffer(struct rt_epoch_snapshot *const *set,unsigned int count,
                                          const void *buffer,__UINTPTR_TYPE__ bytes)
{
 if(!bytes)return 0;
 int error=rt_epoch_snapshot_span(buffer,bytes);if(error)return error;
 error=rt_epoch_capture_overlap(buffer,bytes,set,(__UINTPTR_TYPE__)count*sizeof(*set));if(error)return error;
 for(unsigned int i=0;i<count;++i){
  struct rt_epoch_snapshot *s=set[i];
  error=rt_epoch_capture_overlap(buffer,bytes,s,sizeof(*s));if(error)return error;
  error=rt_epoch_capture_overlap(buffer,bytes,s->targets,(__UINTPTR_TYPE__)s->capacity*sizeof(*s->targets));if(error)return error;
  error=rt_epoch_capture_overlap(buffer,bytes,s->preserved,(__UINTPTR_TYPE__)s->preserved_count*sizeof(*s->preserved));if(error)return error;
  for(unsigned int j=0;j<s->count;++j){
   error=rt_epoch_capture_overlap(buffer,bytes,s->targets[j],rt_epoch_snapshot_storage_bytes(s));if(error)return error;
  }
 }
 return 0;
}
static inline int rt_epoch_snapshot_capture_all(struct rt_epoch_snapshot *const *set,unsigned int count)
{
 __UINTPTR_TYPE__ control_bytes;
 if(!count||!set||__builtin_mul_overflow((__UINTPTR_TYPE__)count,sizeof(*set),&control_bytes))return -22;
 unsigned int captured=0;
 for(unsigned int i=0;i<count;++i){
  struct rt_epoch_snapshot *s=set[i];
  if(!s||!s->enumerated||s->count>s->capacity||
     __builtin_mul_overflow((__UINTPTR_TYPE__)s->capacity,sizeof(*s->targets),&control_bytes)||
     __builtin_mul_overflow((__UINTPTR_TYPE__)s->preserved_count,sizeof(*s->preserved),&control_bytes))return -22;
  for(unsigned int j=0;j<i;++j)if(set[j]==s)return -22;
  captured+=!!s->captured;
 }
 if(captured)return captured==count?0:-22;
 // Validate the whole transaction before clearing a hole or copying a value.
 for(unsigned int i=0;i<count;++i){
  struct rt_epoch_snapshot *s=set[i];
  const void *buffers[]={s->frame,s->backup};
  __UINTPTR_TYPE__ sizes[]={s->frame_bytes,(__UINTPTR_TYPE__)s->capacity*rt_epoch_snapshot_storage_bytes(s)};
  for(unsigned int b=0;b<2;++b){
   int error=rt_epoch_capture_buffer(set,count,buffers[b],sizes[b]);if(error)return error;
   for(unsigned int j=0;j<=i;++j){
    struct rt_epoch_snapshot *p=set[j];
    if(j<i||b){error=rt_epoch_capture_overlap(buffers[b],sizes[b],p->frame,p->frame_bytes);if(error)return error;}
    if(j<i){error=rt_epoch_capture_overlap(buffers[b],sizes[b],p->backup,
       (__UINTPTR_TYPE__)p->capacity*rt_epoch_snapshot_storage_bytes(p));if(error)return error;}
   }
  }
  for(unsigned int j=0;j<s->count;++j)for(unsigned int p=0;p<i;++p){
   int error=rt_epoch_snapshot_overlaps(set[p],s->targets[j],rt_epoch_snapshot_storage_bytes(s));if(error)return error;
  }
 }
 for(unsigned int i=0;i<count;++i){
  struct rt_epoch_snapshot *s=set[i];unsigned int storage=rt_epoch_snapshot_storage_bytes(s);
  if(s->preserved_count){
   __builtin_memset(rt_epoch_records(s->frame),0,s->capacity*s->record_bytes);
   __builtin_memset(s->backup,0,s->capacity*storage);
  }
  for(unsigned int j=0;j<s->count;++j){
   rt_epoch_snapshot_copy_bytes(s,s->backup+j*storage,s->targets[j],storage);
   rt_epoch_snapshot_copy(s,rt_epoch_records(s->frame)+j*s->record_bytes,s->targets[j]);
  }
  struct rt_epoch_population_header *header=s->frame;header->count=s->count;header->reserved=0;s->captured=1;
 }
 return 0;
}
static inline int rt_epoch_snapshot_prepare_captured(struct rt_epoch_snapshot *s,void *frame,unsigned int bytes)
{
 if(!s->captured||s->frame!=frame||s->frame_bytes!=bytes)return -22;
 s->ready=1;return 0;
}
#endif
