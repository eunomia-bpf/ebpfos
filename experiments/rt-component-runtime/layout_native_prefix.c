/* SPDX-License-Identifier: GPL-2.0-only */
/* Separate native oracle only. Each reference invocation uses the original
 * Linux algorithm and original 24-byte record, independently of source relayout.
 * It is absent from the BPF object; only the native bootstrap branch calls it. */
#include "layout_types.h"
extern unsigned int oracle_minmax_running_min(struct minmax *,unsigned int,unsigned int,unsigned int);
extern unsigned int oracle_minmax_running_max(struct minmax *,unsigned int,unsigned int,unsigned int);
unsigned int v2_minmax_running_min(struct minmax_v2 *object,unsigned int window,unsigned int time,unsigned int value)
{
 struct minmax reference;
 __builtin_memcpy(reference.s,object->s,sizeof(reference.s));
 unsigned int result=oracle_minmax_running_min(&reference,window,time,value);
 __builtin_memcpy(object->s,reference.s,sizeof(reference.s));
 return result;
}
unsigned int v2_minmax_running_max(struct minmax_v2 *object,unsigned int window,unsigned int time,unsigned int value)
{
 struct minmax reference;
 __builtin_memcpy(reference.s,object->s,sizeof(reference.s));
 unsigned int result=oracle_minmax_running_max(&reference,window,time,value);
 __builtin_memcpy(object->s,reference.s,sizeof(reference.s));
 return result;
}
