/* SPDX-License-Identifier: GPL-2.0-only */
#include "reference_fixture.h"
extern void v1_pcpu_block_update(struct pcpu_block_md *,int,int);
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define rt_reference_loop rt_reference_native_loop
#else
/* Separate diagnostic control from the owned Linux record: changing the
 * release flag must not write back any source state while its call runs. */
volatile struct rt_reference_hold rt_reference_hold __attribute__((section(".data.reference")))={0};
struct pcpu_block_md rt_reference_owned;
static long (*rt_reference_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long wait_for_release(unsigned int ordinal,void *unused)
{
 (void)unused;
 __sync_val_compare_and_swap(&rt_reference_hold.entered,0,1);
 if(__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0))return 1;
 rt_reference_hold.turns=ordinal+1;return 0;
}
__attribute__((section("syscall"),used)) int rt_pcpu_reference(struct rt_reference_call *request)
{
 request->before=RT_REFERENCE_VARIANT;
 v1_pcpu_block_update(&rt_reference_owned,request->start,request->end);
 if(request->hold){
  /* Bounded diagnostic delay, never a cap on Linux work. Expiry fails the
   * test instead of admitting publication or completing a partial call. */
  rt_reference_loop(8388608,wait_for_release,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0)){
   rt_reference_hold.timed_out=1;return -110;
  }
 }
 v1_pcpu_block_update(&rt_reference_owned,request->end,request->end+1);
 request->after=RT_REFERENCE_VARIANT;request->block=rt_reference_owned;return 0;
}
char rt_reference_entry_license[] __attribute__((section("license"),used))="GPL";
