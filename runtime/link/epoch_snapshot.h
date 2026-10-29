/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_EPOCH_SNAPSHOT_H
#define RT_EPOCH_SNAPSHOT_H
#include "epoch_population.h"
/* Staged native source adapters supply storage and enumerate live payloads.
 * Every operation here belongs to one stopped transaction. targets are not
 * object references: begin discards them before the next enumeration, and
 * restore is valid only before that same stopped transaction returns.
 */
struct rt_epoch_range { unsigned int offset,bytes; };
struct rt_epoch_snapshot {
 void **targets;
 unsigned char *backup;
 unsigned int capacity,record_bytes,count;
 int ready;
 /* Sorted ranges are unchanged live state, not part of any temporary copy. */
 const struct rt_epoch_range *preserved;
 unsigned int preserved_count;
 /* Zero retains the equal-size protocol. Storage is the source allocator
  * extent, independent of either layout; it must not contain other objects. */
 unsigned int target_bytes,storage_bytes;
};
static inline unsigned char *rt_epoch_records(void *frame)
{return (unsigned char *)frame+sizeof(struct rt_epoch_population_header);}
static inline const unsigned char *rt_epoch_const_records(const void *frame)
{return (const unsigned char *)frame+sizeof(struct rt_epoch_population_header);}
static inline unsigned int rt_epoch_snapshot_target_bytes(const struct rt_epoch_snapshot *snapshot)
{return snapshot->target_bytes?snapshot->target_bytes:snapshot->record_bytes;}
static inline unsigned int rt_epoch_snapshot_storage_bytes(const struct rt_epoch_snapshot *snapshot)
{return snapshot->storage_bytes?snapshot->storage_bytes:snapshot->record_bytes;}
static inline int rt_epoch_snapshot_frame_bytes(const struct rt_epoch_snapshot *snapshot,unsigned int stride,unsigned int bytes)
{
 unsigned int prefix=sizeof(struct rt_epoch_population_header);
 if(!stride||snapshot->capacity>(~0U-prefix)/stride)return -7;
 return bytes==prefix+snapshot->capacity*stride?0:-22;
}
static inline int rt_epoch_snapshot_frame(const struct rt_epoch_snapshot *snapshot,unsigned int bytes)
{return rt_epoch_snapshot_frame_bytes(snapshot,snapshot->record_bytes,bytes);}
static inline void rt_epoch_snapshot_copy_bytes(const struct rt_epoch_snapshot *snapshot,void *destination,const void *source,unsigned int bytes)
{
 unsigned int at=0;
 for(unsigned int i=0;i<snapshot->preserved_count;++i){
  unsigned int end=snapshot->preserved[i].offset;
  __builtin_memcpy((unsigned char *)destination+at,(const unsigned char *)source+at,end-at);
  at=end+snapshot->preserved[i].bytes;
 }
 __builtin_memcpy((unsigned char *)destination+at,(const unsigned char *)source+at,bytes-at);
}
static inline void rt_epoch_snapshot_copy(const struct rt_epoch_snapshot *snapshot,void *destination,const void *source)
{rt_epoch_snapshot_copy_bytes(snapshot,destination,source,snapshot->record_bytes);}
/* Commit one converted record; unused allocator capacity is no live field.
 * Erasing its managed tail gives shrink the same defined padding as conversion.
 * The full original extent remains in backup for a failed transaction. */
static inline void rt_epoch_snapshot_write(const struct rt_epoch_snapshot *snapshot,void *destination,const void *source)
{
 unsigned int target=rt_epoch_snapshot_target_bytes(snapshot),storage=rt_epoch_snapshot_storage_bytes(snapshot);
 rt_epoch_snapshot_copy_bytes(snapshot,destination,source,target);
 __builtin_memset((unsigned char *)destination+target,0,storage-target);
}
static inline int rt_epoch_snapshot_begin(struct rt_epoch_snapshot *snapshot,void *frame,unsigned int bytes)
{
 struct rt_epoch_population_header *header=frame;
 snapshot->ready=0;snapshot->count=0;
 int error=rt_epoch_snapshot_frame(snapshot,bytes);if(error)return error;
 unsigned int target=rt_epoch_snapshot_target_bytes(snapshot),storage=rt_epoch_snapshot_storage_bytes(snapshot);
 if(storage<snapshot->record_bytes||storage<target)return -22;
 if(snapshot->capacity>(~0U-sizeof(*header))/storage ||
    snapshot->capacity>(~0U-sizeof(*header))/target)return -7;
 unsigned int end=0;
 if(snapshot->preserved_count&&!snapshot->preserved)return -22;
 for(unsigned int i=0;i<snapshot->preserved_count;++i){
  const struct rt_epoch_range *range=&snapshot->preserved[i];
  if(!range->bytes||range->offset<end||range->offset>snapshot->record_bytes||
     range->bytes>snapshot->record_bytes-range->offset||range->offset>target||
     range->bytes>target-range->offset)return -22;
  end=range->offset+range->bytes;
 }
 if(snapshot->preserved_count){
  __builtin_memset(rt_epoch_records(frame),0,snapshot->capacity*snapshot->record_bytes);
  __builtin_memset(snapshot->backup,0,snapshot->capacity*storage);
 }
 header->count=0;header->reserved=0;return 0;
}
static inline int rt_epoch_snapshot_add(struct rt_epoch_snapshot *snapshot,void *frame,void *payload)
{
 if(snapshot->count==snapshot->capacity)return -7;
 unsigned int offset=snapshot->count*snapshot->record_bytes;
 snapshot->targets[snapshot->count]=payload;
 rt_epoch_snapshot_copy_bytes(snapshot,snapshot->backup+snapshot->count*rt_epoch_snapshot_storage_bytes(snapshot),
                              payload,rt_epoch_snapshot_storage_bytes(snapshot));
 rt_epoch_snapshot_copy(snapshot,rt_epoch_records(frame)+offset,payload);
 ++snapshot->count;return 0;
}
static inline void rt_epoch_snapshot_finish(struct rt_epoch_snapshot *snapshot,void *frame)
{
 ((struct rt_epoch_population_header *)frame)->count=snapshot->count;snapshot->ready=1;
}
static inline int rt_epoch_snapshot_commit(struct rt_epoch_snapshot *snapshot,const void *frame,unsigned int bytes)
{
 const struct rt_epoch_population_header *header=frame;
 int error=rt_epoch_snapshot_frame_bytes(snapshot,rt_epoch_snapshot_target_bytes(snapshot),bytes);if(error)return error;
 if(!snapshot->ready||header->count!=snapshot->count)return -22;
 for(unsigned int i=0;i<snapshot->count;++i)
  rt_epoch_snapshot_write(snapshot,snapshot->targets[i],rt_epoch_const_records(frame)+i*rt_epoch_snapshot_target_bytes(snapshot));
 return 0;
}
static inline void rt_epoch_snapshot_restore(struct rt_epoch_snapshot *snapshot)
{
 if(!snapshot->ready)return;
 for(unsigned int i=0;i<snapshot->count;++i)
  rt_epoch_snapshot_copy_bytes(snapshot,snapshot->targets[i],snapshot->backup+i*rt_epoch_snapshot_storage_bytes(snapshot),
                               rt_epoch_snapshot_storage_bytes(snapshot));
 snapshot->ready=0;
}
#endif
