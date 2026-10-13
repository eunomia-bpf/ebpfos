/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/mm_types.h>
#include "reference_call.h"
extern void RT_VM_SOURCE(struct mm_struct *,vm_flags_t,long);
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define rt_reference_loop rt_reference_native_loop
#if RT_REFERENCE_VARIANT==1
struct mm_struct rt_vm_reference_owned={.total_vm=101,.exec_vm=13,.stack_vm=17,.data_vm=19};
unsigned int rt_vm_reference_extent(void){return sizeof(rt_vm_reference_owned);}
void rt_vm_reference_snapshot(void *target){__builtin_memcpy(target,&rt_vm_reference_owned,sizeof(rt_vm_reference_owned));}
#else
extern struct mm_struct rt_vm_reference_owned;
#endif
#else
struct mm_struct rt_vm_reference_owned __attribute__((section(".data.vmowned")))={.total_vm=101,.exec_vm=13,.stack_vm=17,.data_vm=19};
volatile struct rt_reference_hold rt_reference_hold __attribute__((section(".data.reference")))={0};
static long (*rt_reference_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long wait_for_release(unsigned int ordinal,void *unused)
{
 (void)unused;__sync_val_compare_and_swap(&rt_reference_hold.entered,0,1);
 if(__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0))return 1;
#ifdef RT_REFERENCE_HOLD_DELAY
 /* Diagnostic pacing only: allow the controller to finish preparing every
  * entry under host contention before this finite held-call test expires. */
 for(unsigned int i=0;i<128;++i)__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0);
#endif
 rt_reference_hold.turns=ordinal+1;return 0;
}
__attribute__((section("syscall"),used)) int rt_vm_reference(struct rt_reference_call *request)
{
 request->before=RT_REFERENCE_VARIANT;
 RT_VM_SOURCE(&rt_vm_reference_owned,request->flags,request->pages);
 if(request->hold){
  rt_reference_loop(8388608,wait_for_release,(void *)0,0);
  if(!__sync_val_compare_and_swap(&rt_reference_hold.stop,0,0)){rt_reference_hold.timed_out=1;return -110;}
 }
#ifdef RT_REFERENCE_STORAGE
 RT_VM_SOURCE(&rt_vm_reference_owned,request->flags,request->retain?0:-request->pages);
#else
 RT_VM_SOURCE(&rt_vm_reference_owned,request->flags,-request->pages);
#endif
 request->after=RT_REFERENCE_VARIANT;
 request->block=(struct rt_vm_reference_state){rt_vm_reference_owned.total_vm,rt_vm_reference_owned.exec_vm,rt_vm_reference_owned.stack_vm,rt_vm_reference_owned.data_vm};
 return 0;
}
char rt_reference_entry_license[] __attribute__((section("license"),used))="GPL";
