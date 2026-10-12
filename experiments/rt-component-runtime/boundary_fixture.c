/* SPDX-License-Identifier: GPL-2.0-only */
/* Test entry/observer only. bpf_loop delays an actual source-call segment;
 * it implements no product admission, publication or retirement policy. */
#include "boundary_fixture.h"
#define SEC(s) __attribute__((section(s), used))
extern unsigned int minmax_running_min(struct minmax *, unsigned int, unsigned int, unsigned int);
struct rt_boundary_data rt_boundary_data;
struct loop_context { unsigned int slot, phase; ebpfos_u64 version, incarnation; int result; };
static long boundary_loop(unsigned int index, void *opaque)
{
 (void)index;
 struct loop_context *ctx = opaque;
 if (ctx->slot >= RT_BOUNDARY_SLOTS) { ctx->result = -22; return 1; }
 struct ebpfos_execution_slot *slot = &rt_boundary_data.slots[ctx->slot];
#ifdef RT_ADMISSION_TEST
 if (ctx->phase == 3)
  return __sync_val_compare_and_swap(&rt_boundary_data.preentry_released, 0, 0) != 0;
#endif
 if (ctx->phase == 0) {
  if (!ctx->incarnation) {
#ifdef RT_ADMISSION_TEST
   long long result = ebpfos_execution_begin_bound(&rt_boundary_data.inventory, slot,
                                                   &rt_boundary_data.binding, EBPFOS_TASK_SEGMENT);
   if (result == -11 && __sync_val_compare_and_swap(&rt_boundary_data.binding.closed, 0, 0)) {
    ctx->result = -11; return 1;
   }
#else
   long long result = ebpfos_execution_begin(&rt_boundary_data.inventory, slot, ctx->version,
                                              EBPFOS_TASK_SEGMENT);
#endif
   if (result == -11) return 0;
   if (result < 0) { ctx->result = (int)result; return 1; }
   ctx->incarnation = result;
  }
  ctx->result = ebpfos_execution_change(&rt_boundary_data.inventory, slot, ctx->incarnation,
                                        EBPFOS_PENDING_ENTRY, EBPFOS_EXECUTING);
  return ctx->result != -11;
 }
 if (ctx->phase == 1)
  return __sync_val_compare_and_swap(&rt_boundary_data.released[ctx->slot], 0, 0) != 0;
 ctx->result = ebpfos_execution_change(&rt_boundary_data.inventory, slot, ctx->incarnation,
                                       EBPFOS_EXECUTING, 0);
 return ctx->result != -11;
}
#ifdef RT_BOUNDARY_NATIVE
static long fixture_loop(unsigned int count, long (*callback)(unsigned int, void *), void *ctx, unsigned long flags)
{
 (void)flags;
 for (unsigned int i = 0; i < count; ++i) if (callback(i, ctx)) return i+1;
 return count;
}
#else
static long (*fixture_loop)(unsigned int, long (*)(unsigned int, void *), void *, unsigned long) = (void *)181;
#endif
SEC("syscall") int rt_boundary_worker(const struct rt_boundary_request *request)
{
 if (request->slot >= RT_BOUNDARY_SLOTS) return -22;
 unsigned int slot = request->slot;
 struct loop_context ctx = {slot, 0, request->version, 0, -11};
#ifdef RT_ADMISSION_TEST
 /* The pre-entry delay holds only stable request scalars. No source object,
  * layout or code binding has been selected before reservation. */
 if (request->operation == 10) {
  __sync_lock_test_and_set(&rt_boundary_data.preentry_waiting, 1);
  ctx.phase = 3;
  for (unsigned int round = 0; round < 16; ++round) {
   fixture_loop(8388608, boundary_loop, &ctx, 0);
   if (__sync_val_compare_and_swap(&rt_boundary_data.preentry_released, 0, 0)) break;
  }
  if (!__sync_val_compare_and_swap(&rt_boundary_data.preentry_released, 0, 0)) return -110;
  ctx.phase = 0;
 }
#endif
 fixture_loop(8388608, boundary_loop, &ctx, 0);
 if (ctx.result) return ctx.result;
 volatile ebpfos_u64 locals[4];
 for (unsigned int i = 0; i < 4; ++i) locals[i] = request->seed+i;
 struct rt_observation *observation = &rt_boundary_data.observations[slot];
 for (unsigned int i = 0; i < 3; ++i) {
  observation->state.s[i].t = 0xfffffff0U+request->seed;
  observation->state.s[i].v = 100+request->seed;
 }
 observation->calls = 0;
 observation->returned = minmax_running_min(&observation->state, 16, 0xfffffff1U+request->seed, 99+request->seed);
 ++observation->calls;
 __sync_fetch_and_or(&rt_boundary_data.waiting, 1U << slot);
 ctx.phase = 1;
#ifdef RT_ADMISSION_TEST
 if (request->operation != 11) {
#endif
 for (unsigned int round = 0; round < 16; ++round) {
  fixture_loop(8388608, boundary_loop, &ctx, 0);
  if (__sync_val_compare_and_swap(&rt_boundary_data.released[slot], 0, 0)) break;
 }
 if (!__sync_val_compare_and_swap(&rt_boundary_data.released[slot], 0, 0)) return -110;
#ifdef RT_ADMISSION_TEST
 }
#endif
 observation->returned = minmax_running_min(&observation->state, 16, 17+request->seed, 94+request->seed);
 ++observation->calls;
 for (unsigned int i = 0; i < 4; ++i)
  if (locals[i] != request->seed+i) __sync_fetch_and_add(&rt_boundary_data.local_errors, 1);
 ctx.phase = 2; ctx.result = -11;
 fixture_loop(8388608, boundary_loop, &ctx, 0);
 return ctx.result;
}
SEC("syscall") int rt_boundary_control(const struct rt_boundary_request *request)
{
#ifdef RT_ADMISSION_TEST
 if (request->operation == 3)
  return ebpfos_execution_close(&rt_boundary_data.inventory, &rt_boundary_data.binding);
 if (request->operation == 4)
  return ebpfos_execution_reopen(&rt_boundary_data.inventory, &rt_boundary_data.binding, request->version);
 if (request->operation == 5) {
  __sync_lock_test_and_set(&rt_boundary_data.preentry_released, 1);
  return 0;
 }
#endif
 if (request->operation == 0) {
  if (request->slot >= RT_BOUNDARY_SLOTS) return -22;
  __sync_lock_test_and_set(&rt_boundary_data.released[request->slot], 1);
  return 0;
 }
 if (request->operation == 2) {
  if (request->slot >= RT_BOUNDARY_SLOTS) return -22;
  return ebpfos_execution_change(&rt_boundary_data.inventory, &rt_boundary_data.slots[request->slot],
                                  request->incarnation, EBPFOS_EXECUTING, 0);
 }
 long long snapshot = ebpfos_execution_snapshot(&rt_boundary_data.inventory);
 if (snapshot < 0) return (int)snapshot;
 ebpfos_u64 generation = snapshot;
 int error;
 ebpfos_drain_begin(&rt_boundary_data.scan, request->version, RT_BOUNDARY_SLOTS, generation);
 for (unsigned int i = 0; i < RT_BOUNDARY_SLOTS; ++i) {
  snapshot = ebpfos_execution_snapshot(&rt_boundary_data.inventory);
  if (snapshot < 0) return (int)snapshot;
  generation = snapshot;
  error = ebpfos_drain_consider(&rt_boundary_data.scan, &rt_boundary_data.slots[i].record, generation);
  if (error) return error;
 }
 snapshot = ebpfos_execution_snapshot(&rt_boundary_data.inventory);
 if (snapshot < 0) return (int)snapshot;
 generation = snapshot;
 return ebpfos_drain_finish(&rt_boundary_data.scan, generation);
}
char rt_boundary_license[] SEC("license") = "GPL";
