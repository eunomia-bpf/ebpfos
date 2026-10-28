/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_EPOCH_SNAPSHOT_H
#define RT_EPOCH_SNAPSHOT_H
#include "epoch_population.h"
/* Staged native source adapters supply storage and enumerate live payloads.
 * Every operation here belongs to one stopped transaction. targets are not
 * object references: begin discards them before the next enumeration, and
 * restore is valid only before that same stopped transaction returns.
 */
struct rt_epoch_snapshot {
 void **targets;
 unsigned char *backup;
 unsigned int capacity,record_bytes,count;
 int ready;
};
static inline unsigned char *rt_epoch_records(void *frame)
{return (unsigned char *)frame+sizeof(struct rt_epoch_population_header);}
static inline const unsigned char *rt_epoch_const_records(const void *frame)
{return (const unsigned char *)frame+sizeof(struct rt_epoch_population_header);}
static inline int rt_epoch_snapshot_frame(const struct rt_epoch_snapshot *snapshot,unsigned int bytes)
{
 unsigned int prefix=sizeof(struct rt_epoch_population_header);
 if(!snapshot->record_bytes||snapshot->capacity>(~0U-prefix)/snapshot->record_bytes)return -7;
 return bytes==prefix+snapshot->capacity*snapshot->record_bytes?0:-22;
}
static inline int rt_epoch_snapshot_begin(struct rt_epoch_snapshot *snapshot,void *frame,unsigned int bytes)
{
 struct rt_epoch_population_header *header=frame;
 snapshot->ready=0;snapshot->count=0;
 int error=rt_epoch_snapshot_frame(snapshot,bytes);if(error)return error;
 header->count=0;header->reserved=0;return 0;
}
static inline int rt_epoch_snapshot_add(struct rt_epoch_snapshot *snapshot,void *frame,void *payload)
{
 if(snapshot->count==snapshot->capacity)return -7;
 unsigned int offset=snapshot->count*snapshot->record_bytes;
 snapshot->targets[snapshot->count]=payload;
 __builtin_memcpy(snapshot->backup+offset,payload,snapshot->record_bytes);
 __builtin_memcpy(rt_epoch_records(frame)+offset,payload,snapshot->record_bytes);
 ++snapshot->count;return 0;
}
static inline void rt_epoch_snapshot_finish(struct rt_epoch_snapshot *snapshot,void *frame)
{
 ((struct rt_epoch_population_header *)frame)->count=snapshot->count;snapshot->ready=1;
}
static inline int rt_epoch_snapshot_commit(struct rt_epoch_snapshot *snapshot,const void *frame,unsigned int bytes)
{
 const struct rt_epoch_population_header *header=frame;
 int error=rt_epoch_snapshot_frame(snapshot,bytes);if(error)return error;
 if(!snapshot->ready||header->count!=snapshot->count)return -22;
 for(unsigned int i=0;i<snapshot->count;++i)
  __builtin_memcpy(snapshot->targets[i],rt_epoch_const_records(frame)+i*snapshot->record_bytes,snapshot->record_bytes);
 return 0;
}
static inline void rt_epoch_snapshot_restore(struct rt_epoch_snapshot *snapshot)
{
 if(!snapshot->ready)return;
 for(unsigned int i=0;i<snapshot->count;++i)
  __builtin_memcpy(snapshot->targets[i],snapshot->backup+i*snapshot->record_bytes,snapshot->record_bytes);
 snapshot->ready=0;
}
#endif
