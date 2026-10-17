/* SPDX-License-Identifier: GPL-2.0-only */
/* Cold protocol measurement only. Runtime source is included unchanged and
 * LLVM outlines its functions. Slots stand for stable inventory members; this does
 * not discover live task frames or publish executable code. */
#include "fixture.h"
#include "execution.c"
#include "drain.c"
#ifdef PROTO_NATIVE
#include <time.h>
static unsigned long long time_ns(void)
{
 struct timespec t;
 clock_gettime(CLOCK_MONOTONIC, &t);
 return (unsigned long long)t.tv_sec*1000000000ULL+t.tv_nsec;
}
#define SEC(s)
#else
#define SEC(s) __attribute__((section(s), used))
static unsigned long long (*time_ns)(void) = (void *)5;
#endif
struct scaling_data scaling_data;
SEC("syscall") int scaling_entry(const struct request *request)
{
 unsigned int n=request->entries, op=request->operation;
 if (n != 8 && n != 32 && n != 128) return -22;
 int result=0;
 unsigned long long start=time_ns();
#ifdef NULL_CONTROL
 if (op == EMPTY) return ebpfos_execution_close(0,&scaling_data.bindings[0]);
#endif
 if (op == SETUP) {
  scaling_data.inventory.generation=0;
  for (unsigned int i=0; i<ENTRY_MAX; ++i) {
   scaling_data.bindings[i]=(struct ebpfos_entry_binding){ENTRY_VERSION,0,0};
   scaling_data.slots[i]=(struct ebpfos_execution_slot){0};
  }
  scaling_data.scan=(struct ebpfos_drain_scan){0};
 } else if (op == SCAN) {
  long long generation=ebpfos_execution_snapshot(&scaling_data.inventory);
  if (generation<0) result=(int)generation;
  else {
   result=ebpfos_drain_begin(&scaling_data.scan,ENTRY_VERSION,n,generation);
   for (unsigned int i=0; i<ENTRY_MAX && i<n && !result; ++i)
    result=ebpfos_drain_consider(&scaling_data.scan,&scaling_data.slots[i].record,generation);
   if (!result) result=ebpfos_drain_finish(&scaling_data.scan,generation);
  }
 } else if (op != EMPTY) {
  for (unsigned int i=0; i<ENTRY_MAX && i<n; ++i) {
   if (op == RESERVE) {
    long long token=ebpfos_execution_begin_bound(&scaling_data.inventory,&scaling_data.slots[i],
                                               &scaling_data.bindings[i],EBPFOS_TASK_SEGMENT);
    if (token<0) result=(int)token;
   } else if (op == CLOSE)
    result=ebpfos_execution_close(&scaling_data.inventory,&scaling_data.bindings[i]);
   else if (op == COMPLETE)
    result=ebpfos_execution_change(&scaling_data.inventory,&scaling_data.slots[i],
                                  scaling_data.slots[i].incarnation,EBPFOS_PENDING_ENTRY,0);
   else if (op == REOPEN)
    result=ebpfos_execution_reopen(&scaling_data.inventory,&scaling_data.bindings[i],ENTRY_VERSION);
   else result=-22;
   if (result) break;
  }
 }
 scaling_data.result=result;
 scaling_data.elapsed_ns=time_ns()-start;
 return result;
}
#ifndef PROTO_NATIVE
char scaling_license[] SEC("license")="GPL";
#endif
