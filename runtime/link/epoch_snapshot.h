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
 /* Optional grouped enumeration: buffers stay untouched until capture_all. */
 void *frame;
 unsigned int frame_bytes,enumerated,captured;
 /* The allocation owner supplies one state cell per live object/generation.
  * Ranges name added fields in the new layout; cells pack their bytes in
  * range order. Cells outlive reverse/reapply and are reset on object birth.
  * Enumeration binds cells by object identity, never by saved payload address.
  */
 const struct rt_epoch_range *generation_fields;
 unsigned int generation_field_count,generation_bytes;
 void **generation_states;
 unsigned char *generation_backup;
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
 return bytes<prefix+snapshot->capacity*stride?-22:0;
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
/* Move generation-owned added values only during the stopped commit.
 * A reverse saves current new-layout fields before old-layout stores overlap
 * them. A forward restores them after copying the converted retained fields.
 * The state cells and their backup are separate from payloads and workspaces.
 */
static inline void rt_epoch_snapshot_generation(const struct rt_epoch_snapshot *snapshot,
 unsigned int index,void *payload,int reverse)
{
 unsigned int at=0;
 for(unsigned int i=0;i<snapshot->generation_field_count;++i){
  const struct rt_epoch_range *range=&snapshot->generation_fields[i];
  void *field=(unsigned char *)payload+range->offset;
  void *state=(unsigned char *)snapshot->generation_states[index]+at;
  if(reverse)__builtin_memcpy(state,field,range->bytes);
  else __builtin_memcpy(field,state,range->bytes);
  at+=range->bytes;
 }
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
/* Allocation spans, including spare capacity, must be exclusive. Checking only
 * live field bytes would miss commit's tail clear and rollback's full extent.
 * Address arithmetic belongs to the stopped Native adapter, never an ordinary
 * version. It does not prove that an address denotes a live owned allocation.
 */
static inline int rt_epoch_snapshot_span(const void *payload,__UINTPTR_TYPE__ bytes)
{
 __UINTPTR_TYPE__ address=(__UINTPTR_TYPE__)payload;
 return !address||!bytes||bytes>(~(__UINTPTR_TYPE__)0)-address?-22:0;
}
static inline int rt_epoch_snapshot_overlaps(const struct rt_epoch_snapshot *snapshot,
                                            const void *payload,unsigned int bytes)
{
 (void)snapshot;(void)payload;(void)bytes;
 return 0;
}
/* Previous populations must have been enumerated and finished earlier in this
 * same stopped transaction. Supply every prior population before this one can
 * commit. The grouped callback prepares all of them before its first commit.
 */
static inline int rt_epoch_snapshot_add_disjoint_state(struct rt_epoch_snapshot *snapshot,void *frame,void *payload,
                                                 struct rt_epoch_snapshot *const *previous,unsigned int previous_count,void *generation_state)
{
 if(!snapshot->targets||!snapshot->backup||(previous_count&&!previous))return -22;
 if(snapshot->count>=snapshot->capacity)return -7;
 unsigned int extent=rt_epoch_snapshot_storage_bytes(snapshot);
 int error=rt_epoch_snapshot_span(payload,extent);if(error)return error;
 error=rt_epoch_snapshot_overlaps(snapshot,payload,extent);if(error)return error;
 for(unsigned int i=0;i<previous_count;++i){
  struct rt_epoch_snapshot *other=previous[i];
  if(!other||other->count>other->capacity||
     (other->count&&!other->targets))return -22;
  error=rt_epoch_snapshot_overlaps(other,payload,extent);if(error)return error;
 }
 unsigned int offset=snapshot->count*snapshot->record_bytes;
 snapshot->targets[snapshot->count]=payload;
 if(snapshot->generation_field_count){
  snapshot->generation_states[snapshot->count]=generation_state;
  __builtin_memcpy(snapshot->generation_backup+snapshot->count*snapshot->generation_bytes,
                   generation_state,snapshot->generation_bytes);
 }
 rt_epoch_snapshot_copy_bytes(snapshot,snapshot->backup+snapshot->count*rt_epoch_snapshot_storage_bytes(snapshot),
                              payload,rt_epoch_snapshot_storage_bytes(snapshot));
 rt_epoch_snapshot_copy(snapshot,rt_epoch_records(frame)+offset,payload);
 ++snapshot->count;return 0;
}
static inline int rt_epoch_snapshot_add_disjoint(struct rt_epoch_snapshot *snapshot,void *frame,void *payload,
 struct rt_epoch_snapshot *const *previous,unsigned int previous_count)
{return rt_epoch_snapshot_add_disjoint_state(snapshot,frame,payload,previous,previous_count,0);}
static inline int rt_epoch_snapshot_add_state(struct rt_epoch_snapshot *snapshot,void *frame,void *payload,void *generation_state)
{return rt_epoch_snapshot_add_disjoint_state(snapshot,frame,payload,0,0,generation_state);}
static inline int rt_epoch_snapshot_add(struct rt_epoch_snapshot *snapshot,void *frame,void *payload)
{return rt_epoch_snapshot_add_disjoint(snapshot,frame,payload,0,0);}
static inline void rt_epoch_snapshot_finish(struct rt_epoch_snapshot *snapshot,void *frame)
{
 ((struct rt_epoch_population_header *)frame)->count=snapshot->count;snapshot->ready=1;
}
static inline int rt_epoch_snapshot_commit_version(struct rt_epoch_snapshot *snapshot,const void *frame,unsigned int bytes,int reverse)
{
 int error=rt_epoch_snapshot_frame_bytes(snapshot,rt_epoch_snapshot_target_bytes(snapshot),bytes);if(error)return error;
 for(unsigned int i=0;i<snapshot->count;++i){
  if(reverse)rt_epoch_snapshot_generation(snapshot,i,snapshot->targets[i],1);
  rt_epoch_snapshot_write(snapshot,snapshot->targets[i],rt_epoch_const_records(frame)+i*rt_epoch_snapshot_target_bytes(snapshot));
  if(!reverse)rt_epoch_snapshot_generation(snapshot,i,snapshot->targets[i],0);
 }
 return 0;
}
static inline int rt_epoch_snapshot_commit(struct rt_epoch_snapshot *snapshot,const void *frame,unsigned int bytes)
{return rt_epoch_snapshot_commit_version(snapshot,frame,bytes,0);}
static inline void rt_epoch_snapshot_restore(struct rt_epoch_snapshot *snapshot)
{
 for(unsigned int i=0;i<snapshot->count;++i){
  rt_epoch_snapshot_copy_bytes(snapshot,snapshot->targets[i],snapshot->backup+i*rt_epoch_snapshot_storage_bytes(snapshot),
                               rt_epoch_snapshot_storage_bytes(snapshot));
  if(snapshot->generation_field_count)
   __builtin_memcpy(snapshot->generation_states[i],snapshot->generation_backup+i*snapshot->generation_bytes,
                    snapshot->generation_bytes);
 }
 snapshot->ready=0;
}
#endif
