/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_PCPU_PERCPU_STORAGE_H
#define RT_PCPU_PERCPU_STORAGE_H
#include "pcpu_types.h"
#define RT_PCPU_CPUS 4 /* Reserved four-CPU KVM fixture, not a product limit. */
#if defined(EBPFOS_LOAD_NATIVE_ORACLE) || defined(__cplusplus)
#ifdef __cplusplus
extern "C" {
#endif
extern struct pcpu_block_md rt_pcpu_old[RT_PCPU_CPUS];
extern struct pcpu_block_md_v2 rt_pcpu_new[RT_PCPU_CPUS];
extern unsigned rt_native_cpu(void);
static inline struct pcpu_block_md *rt_pcpu_old_at(unsigned cpu)
{return cpu<RT_PCPU_CPUS?&rt_pcpu_old[cpu]:(struct pcpu_block_md *)0;}
static inline struct pcpu_block_md_v2 *rt_pcpu_new_at(unsigned cpu)
{return cpu<RT_PCPU_CPUS?&rt_pcpu_new[cpu]:(struct pcpu_block_md_v2 *)0;}
#ifdef __cplusplus
}
#endif
#else
/* Standard BTF-described PERCPU_ARRAY maps. All CPU cells remain referenced
 * by the manager and every loaded layout user; ordinary source calls receive
 * a typed record directly, with no switching lookup inside Linux code. */
struct rt_pcpu_old_map {int (*type)[6];int (*max_entries)[1];unsigned *key;struct pcpu_block_md *value;};
struct rt_pcpu_new_map {int (*type)[6];int (*max_entries)[1];unsigned *key;struct pcpu_block_md_v2 *value;};
extern struct rt_pcpu_old_map rt_pcpu_old;
extern struct rt_pcpu_new_map rt_pcpu_new;
static void *(*rt_lookup_cpu)(const void *,const void *,unsigned)=(void *)195;
static inline struct pcpu_block_md *rt_pcpu_old_at(unsigned cpu)
{unsigned key=0;return rt_lookup_cpu(&rt_pcpu_old,&key,cpu);}
static inline struct pcpu_block_md_v2 *rt_pcpu_new_at(unsigned cpu)
{unsigned key=0;return rt_lookup_cpu(&rt_pcpu_new,&key,cpu);}
#endif
#endif
