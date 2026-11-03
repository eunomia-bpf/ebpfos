/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_STATIC_POPULATION_H
#define RT_STATIC_POPULATION_H
#include "epoch_capture.h"
/* Emitted by the compiler from original storage declarations. Dimensions stay
 * symbolic, so a large C array does not create a large descriptor table.
 * Use only inside an epoch after every source user has drained. Static storage
 * then needs no reference lease; automatic objects have no remaining frame.
 */
struct rt_static_dimension { unsigned long long count, stride; };
struct rt_static_span {
 void *base;
 unsigned long long offset, bytes, extent;
 const struct rt_static_dimension *dimensions;
 unsigned int dimension_count, type;
};
static inline int rt_static_population_enumerate(struct rt_epoch_snapshot *snapshot,
 void *frame,unsigned int bytes,const struct rt_static_span *spans,
 unsigned int span_count,unsigned int type)
{
 int error=rt_epoch_snapshot_enumerate(snapshot,frame,bytes);if(error)return error;
 for(unsigned int s=0;s<span_count;++s){
  const struct rt_static_span *span=&spans[s];if(span->type!=type)continue;
  unsigned long long count=1,end=span->offset;
  if(span->bytes!=rt_epoch_snapshot_storage_bytes(snapshot)||
     span->offset>span->extent||span->bytes>span->extent-span->offset||
     (span->dimension_count&&!span->dimensions))return -22;
  for(unsigned int d=0;d<span->dimension_count;++d){
   const struct rt_static_dimension *dim=&span->dimensions[d];unsigned long long tail;
   if(!dim->count||!dim->stride||__builtin_mul_overflow(count,dim->count,&count)||
      __builtin_mul_overflow(dim->count-1,dim->stride,&tail)||
      __builtin_add_overflow(end,tail,&end))return -22;
  }
  if(end>span->extent||span->bytes>span->extent-end||
     count>snapshot->capacity-snapshot->count)return -7;
  error=rt_epoch_snapshot_span(span->base,span->extent);if(error)return error;
  for(unsigned long long i=0;i<count;++i){
   unsigned long long rest=i,offset=span->offset;
   for(unsigned int d=span->dimension_count;d>0;--d){
    const struct rt_static_dimension *dim=&span->dimensions[d-1];
    offset+=(rest%dim->count)*dim->stride;rest/=dim->count;
   }
   error=rt_epoch_snapshot_enumerate_add(snapshot,(unsigned char *)span->base+offset);
   if(error)return error;
  }
 }
 rt_epoch_snapshot_enumerate_finish(snapshot);return 0;
}
#endif
