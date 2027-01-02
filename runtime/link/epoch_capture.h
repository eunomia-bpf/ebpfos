/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef RT_EPOCH_CAPTURE_H
#define RT_EPOCH_CAPTURE_H
#include "epoch_snapshot.h"
/* Descriptors and address arrays are private Native control storage.
 * Grouped enumeration records payloads before copying their data buffers. */
static inline int rt_epoch_snapshot_enumerate(struct rt_epoch_snapshot *s,void *frame,unsigned int bytes)
{
 s->ready=0;s->count=0;s->enumerated=0;s->captured=0;s->frame=frame;s->frame_bytes=bytes;
 return 0;
}
static inline int rt_epoch_snapshot_enumerate_add_state(struct rt_epoch_snapshot *s,void *payload,void *generation_state)
{
 s->targets[s->count]=payload;
 if(s->generation_field_count)s->generation_states[s->count]=generation_state;
 ++s->count;return 0;
}
static inline int rt_epoch_snapshot_enumerate_add(struct rt_epoch_snapshot *s,void *payload)
{return rt_epoch_snapshot_enumerate_add_state(s,payload,0);}
static inline void rt_epoch_snapshot_enumerate_finish(struct rt_epoch_snapshot *s)
{s->enumerated=1;}
static inline int rt_epoch_snapshot_capture_all(struct rt_epoch_snapshot *const *set,unsigned int count)
{
 for(unsigned int i=0;i<count;++i){
  struct rt_epoch_snapshot *s=set[i];unsigned int storage=rt_epoch_snapshot_storage_bytes(s);
  if(s->preserved_count){
   __builtin_memset(rt_epoch_records(s->frame),0,s->capacity*s->record_bytes);
   __builtin_memset(s->backup,0,s->capacity*storage);
  }
  for(unsigned int j=0;j<s->count;++j){
   rt_epoch_snapshot_copy_bytes(s,s->backup+j*storage,s->targets[j],storage);
   if(s->generation_field_count)
    __builtin_memcpy(s->generation_backup+j*s->generation_bytes,s->generation_states[j],s->generation_bytes);
   rt_epoch_snapshot_copy(s,rt_epoch_records(s->frame)+j*s->record_bytes,s->targets[j]);
  }
  struct rt_epoch_population_header *header=s->frame;header->count=s->count;header->reserved=0;s->captured=1;
 }
 return 0;
}
static inline int rt_epoch_snapshot_prepare_captured(struct rt_epoch_snapshot *s,void *frame,unsigned int bytes)
{
 (void)frame;(void)bytes;
 s->ready=1;return 0;
}
#endif
