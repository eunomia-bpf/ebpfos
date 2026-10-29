// SPDX-License-Identifier: GPL-2.0-only
/* A generic bounded population callback; field conversion is linked from BTF. */
#include "epoch_population.h"
#define STRING_(s) #s
#define STRING(s) STRING_(s)
#define SECTION(s) __attribute__((section(s),used))
#define KSYM __attribute__((section(".ksyms")))
extern int RT_EPOCH_CONVERT(const void *,unsigned long,void *,unsigned long);
extern int RT_EPOCH_PREPARE(void *buffer,unsigned int buffer__sz) KSYM;
extern int RT_EPOCH_COMMIT(const void *buffer,unsigned int buffer__sz,unsigned int reverse) KSYM;
extern int RT_EPOCH_RESTORE(void) KSYM;
#ifdef RT_EPOCH_COLLECT
extern int RT_EPOCH_COLLECT(void *buffer,unsigned int buffer__sz) KSYM;
#endif
struct rt_epoch_workspace {
 unsigned long long calls;
 struct {struct rt_epoch_population_header header;unsigned char data[RT_EPOCH_CAPACITY*RT_EPOCH_SOURCE_BYTES];} source;
 struct {struct rt_epoch_population_header header;unsigned char data[RT_EPOCH_CAPACITY*RT_EPOCH_TARGET_BYTES];} target;
};
static struct rt_epoch_workspace workspace;
__attribute__((noinline)) int RT_EPOCH_ENTRY(unsigned int action)
{
 int error;unsigned int i,count;
 ++workspace.calls;
 if(action==RT_EPOCH_UNDO)return RT_EPOCH_RESTORE();
#ifdef RT_EPOCH_COLLECT
 if(action==RT_EPOCH_COLLECT_ONLY)return RT_EPOCH_COLLECT(&workspace.source,sizeof(workspace.source));
 if(action==RT_EPOCH_APPLY){
  error=RT_EPOCH_COLLECT(&workspace.source,sizeof(workspace.source));if(error)return error;
 }
#endif
 if(action==RT_EPOCH_COMMIT_ONLY)
  return RT_EPOCH_COMMIT(&workspace.target,sizeof(workspace.target),RT_EPOCH_REVERSE);
 if(action!=RT_EPOCH_APPLY&&action!=RT_EPOCH_PREPARE_ONLY)return -22;
 error=RT_EPOCH_PREPARE(&workspace.source,sizeof(workspace.source));
 if(error)return error;
 count=workspace.source.header.count;
 if(count>RT_EPOCH_CAPACITY)return -7;
 workspace.target.header.count=count;workspace.target.header.reserved=0;
#pragma clang loop unroll(disable)
 for(i=0;i<count;++i){
  error=RT_EPOCH_CONVERT(workspace.source.data+i*RT_EPOCH_SOURCE_BYTES,RT_EPOCH_SOURCE_BYTES,
                         workspace.target.data+i*RT_EPOCH_TARGET_BYTES,RT_EPOCH_TARGET_BYTES);
  if(error)return error;
 }
 return action==RT_EPOCH_PREPARE_ONLY?0:RT_EPOCH_COMMIT(&workspace.target,sizeof(workspace.target),RT_EPOCH_REVERSE);
}
#ifndef RT_EPOCH_GROUP
SECTION("component/" STRING(RT_EPOCH_ENTRY)) int rt_epoch_dispatch(unsigned long *context)
{ return RT_EPOCH_ENTRY(context[0]); }
char LICENSE[] SECTION("license")="GPL";
#endif
