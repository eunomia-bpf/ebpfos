/* SPDX-License-Identifier: GPL-2.0-only */
#include "reference_call.h"
#if defined(RT_REFERENCE_LAYOUT) && RT_REFERENCE_VARIANT==2
extern void v2_pcpu_block_update(struct pcpu_block_md_v2 *,int,int);
#define RT_OWNED rt_reference_owned_v2
#define RT_SOURCE v2_pcpu_block_update
#else
extern void v1_pcpu_block_update(struct pcpu_block_md *,int,int);
#define RT_OWNED rt_reference_owned
#define RT_SOURCE v1_pcpu_block_update
#endif
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define rt_reference_loop rt_reference_native_loop
#else
/* Separate diagnostic control from the owned Linux record: changing the
 * release flag must not write back any source state while its call runs. */
volatile struct rt_reference_hold rt_reference_hold __attribute__((section(".data.reference")))={0};
#ifdef RT_REFERENCE_LAYOUT
#if RT_REFERENCE_VARIANT==2
struct pcpu_block_md_v2 rt_reference_owned_v2 __attribute__((section(".data.layout.new")))={0};
#else
struct pcpu_block_md rt_reference_owned __attribute__((section(".data.layout.old")))={0};
#endif
#else
struct pcpu_block_md rt_reference_owned;
#endif
static long (*rt_reference_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long wait_for_release(unsigned int ordinal,void *unused)
{
 (void)unused;
 __sync_val_compare_and_swap(&rt_reference_hold.entered,0,1);
 if(__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0))return 1;
#ifdef RT_REFERENCE_HOLD_DELAY
 for(unsigned int i=0;i<128;++i)__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0);
#endif
 rt_reference_hold.turns=ordinal+1;return 0;
}
__attribute__((section("syscall"),used)) int rt_pcpu_reference(struct rt_reference_call *request)
{
 request->before=RT_REFERENCE_VARIANT;
 RT_SOURCE(&RT_OWNED,request->start,request->end);
 if(request->hold){
  /* Bounded diagnostic delay, never a cap on Linux work. Expiry fails the
   * test instead of admitting publication or completing a partial call. */
  rt_reference_loop(8388608,wait_for_release,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0)){
   rt_reference_hold.timed_out=1;return -110;
  }
 }
 RT_SOURCE(&RT_OWNED,request->end,request->end+1);
 request->after=RT_REFERENCE_VARIANT;
#if defined(RT_REFERENCE_LAYOUT) && RT_REFERENCE_VARIANT==2
 request->block=(struct pcpu_block_md){RT_OWNED.scan_hint,RT_OWNED.scan_hint_start,RT_OWNED.contig_hint,RT_OWNED.contig_hint_start,
  RT_OWNED.left_free,RT_OWNED.right_free,RT_OWNED.first_free,RT_OWNED.nr_bits};
#else
 request->block=rt_reference_owned;
#endif
 return 0;
}
char rt_reference_entry_license[] __attribute__((section("license"),used))="GPL";
