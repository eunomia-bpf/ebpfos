/* SPDX-License-Identifier: GPL-2.0-only */
/* Test interleaving control, linked only in storage-writer hold fixtures. */
#include "reference_storage_hold.h"
volatile struct rt_storage_hold rt_storage_hold __attribute__((section(".data.storage.hold")))={0};
#ifdef EBPFOS_LOAD_NATIVE_ORACLE
extern long rt_reference_native_loop(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long);
#define storage_loop rt_reference_native_loop
#else
static long (*storage_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long long)=(void *)181;
#endif
static long storage_wait(unsigned int ordinal,void *unused)
{
 (void)ordinal;(void)unused;
 for(unsigned int i=0;i<128;++i)if(__sync_val_compare_and_swap(&rt_storage_hold.stop,0,0))return 1;
 return 0;
}
void ebpfos_test_storage_writer_hold(unsigned int operation)
{
 if(__sync_val_compare_and_swap(&rt_storage_hold.armed,operation,0)!=operation)return;
 __sync_val_compare_and_swap(&rt_storage_hold.entered,0,1);
 storage_loop(8388608,storage_wait,(void *)0,0);
 if(!__sync_val_compare_and_swap(&rt_storage_hold.stop,0,0))rt_storage_hold.timed_out=1;
}
