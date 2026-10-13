/* SPDX-License-Identifier: GPL-2.0-only */
#include "reference_call.h"
#include "pcpu_percpu_storage.h"
#if RT_REFERENCE_VARIANT==2
extern void v2_pcpu_block_update(struct pcpu_block_md_v2 *,int,int);
#define RT_SOURCE v2_pcpu_block_update
#else
extern void v1_pcpu_block_update(struct pcpu_block_md *,int,int);
#define RT_SOURCE v1_pcpu_block_update
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned,long (*)(unsigned,void *),void *,unsigned long long);
#define rt_reference_loop rt_reference_native_loop
#else
volatile struct rt_reference_hold rt_reference_hold __attribute__((section(".data.reference")))={0};
#if RT_REFERENCE_VARIANT==2
struct rt_pcpu_new_map rt_pcpu_new __attribute__((section(".maps"),used));
#else
struct rt_pcpu_old_map rt_pcpu_old __attribute__((section(".maps"),used));
#endif
static unsigned (*rt_native_cpu)(void)=(void *)8;
static long (*rt_reference_loop)(unsigned,long (*)(unsigned,void *),void *,unsigned long long)=(void *)181;
#endif
static long wait_for_release(unsigned ordinal,void *unused)
{
#ifdef RT_REFERENCE_CONCURRENT
 unsigned cpu=*(unsigned *)unused;if(cpu>=RT_PCPU_CPUS)return 1;
 __sync_val_compare_and_swap(&rt_reference_hold.cpu_entered[cpu],0,1);
 if(__sync_val_compare_and_swap(&rt_reference_hold.cpu_stop[cpu],0,0))return 1;
 for(unsigned i=0;i<128;++i)__sync_val_compare_and_swap(&rt_reference_hold.cpu_stop[cpu],0,0);
 (void)ordinal;return 0;
#else
 (void)unused;__sync_val_compare_and_swap(&rt_reference_hold.entered,0,1);
 if(__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0))return 1;
 for(unsigned i=0;i<128;++i)__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0);
 rt_reference_hold.turns=ordinal+1;return 0;
#endif
}
static int rt_pcpu_worker(struct rt_reference_call *request)
{
 unsigned cpu=rt_native_cpu();request->cpu=cpu;if(cpu>=RT_PCPU_CPUS)return -22;
#if RT_REFERENCE_VARIANT==2
 struct pcpu_block_md_v2 *owned=rt_pcpu_new_at(cpu);
#else
 struct pcpu_block_md *owned=rt_pcpu_old_at(cpu);
#endif
 if(!owned)return -2;
 request->before=RT_REFERENCE_VARIANT;RT_SOURCE(owned,request->start,request->end);
 if(request->hold){
#ifdef RT_REFERENCE_CONCURRENT
  unsigned callback_cpu=cpu;
  rt_reference_loop(8388608,wait_for_release,&callback_cpu,0);
  if(!__sync_val_compare_and_swap(&rt_reference_hold.cpu_stop[cpu],0,0))return -110;
#else
  rt_reference_loop(8388608,wait_for_release,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0)){rt_reference_hold.timed_out=1;return -110;}
#endif
 }
 RT_SOURCE(owned,request->end,request->end+1);request->after=RT_REFERENCE_VARIANT;
 request->block=(struct pcpu_block_md){owned->scan_hint,owned->scan_hint_start,owned->contig_hint,owned->contig_hint_start,owned->left_free,owned->right_free,owned->first_free,owned->nr_bits};return 0;
}
__attribute__((section("syscall"),used)) int rt_pcpu_reference(struct rt_reference_call *request)
{return rt_pcpu_worker(request);}
char rt_reference_entry_license[] __attribute__((section("license"),used))="GPL";
