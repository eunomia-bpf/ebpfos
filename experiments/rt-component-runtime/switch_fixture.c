/* SPDX-License-Identifier: GPL-2.0-only */
/* Stable test entry/handover outside both versioned caller/source closures. */
#include "switch_fixture.h"
#define SEC(s) __attribute__((section(s), used))
struct rt_switch_data rt_switch_data;
struct boundary_context { unsigned int slot; ebpfos_u64 incarnation; int result; };
static long enter(unsigned int index, void *opaque)
{
 (void)index; struct boundary_context *ctx = opaque;
 if (ctx->slot >= RT_SWITCH_SLOTS) { ctx->result = -22; return 1; }
 struct ebpfos_execution_slot *slot = &rt_switch_data.slots[ctx->slot];
 if (!ctx->incarnation) {
  long long result = ebpfos_execution_begin_bound(&rt_switch_data.inventory, slot,
                                                  &rt_switch_data.binding, EBPFOS_TASK_SEGMENT);
  if (result == -11 && !__sync_val_compare_and_swap(&rt_switch_data.binding.closed, 0, 0)) return 0;
  if (result < 0) { ctx->result = (int)result; return 1; }
  ctx->incarnation = result;
 }
 ctx->result = ebpfos_execution_change(&rt_switch_data.inventory, slot, ctx->incarnation,
                                       EBPFOS_PENDING_ENTRY, EBPFOS_EXECUTING);
 return ctx->result != -11;
}
static long leave(unsigned int index, void *opaque)
{
 (void)index; struct boundary_context *ctx = opaque;
 if (ctx->slot >= RT_SWITCH_SLOTS) { ctx->result = -22; return 1; }
 ctx->result = ebpfos_execution_change(&rt_switch_data.inventory, &rt_switch_data.slots[ctx->slot],
                                       ctx->incarnation, EBPFOS_EXECUTING, 0);
 return ctx->result != -11;
}
static long released(unsigned int index, void *opaque)
{
 (void)index; unsigned int slot = *(unsigned int *)opaque;
 if (slot >= RT_SWITCH_SLOTS) return 1;
 return __sync_val_compare_and_swap(&rt_switch_data.released[slot], 0, 0) != 0;
}
static long preentry_released(unsigned int index, void *opaque)
{
 (void)index; (void)opaque;
 return __sync_val_compare_and_swap(&rt_switch_data.preentry_released, 0, 0) != 0;
}
#ifdef RT_SWITCH_NATIVE
static long fixture_loop(unsigned int count, long (*callback)(unsigned int, void *), void *ctx, unsigned long flags)
{
 (void)flags;
 for (unsigned int i = 0; i < count; ++i) if (callback(i, ctx)) return i+1;
 return count;
}
#else
static long (*fixture_loop)(unsigned int, long (*)(unsigned int, void *), void *, unsigned long) = (void *)181;
#endif
int rt_switch_hold(unsigned int slot)
{
 if (slot >= RT_SWITCH_SLOTS) return -22;
 unsigned int checkpoint = slot;
 for (unsigned int round = 0; round < 16; ++round) {
  fixture_loop(8388608, released, &checkpoint, 0);
  if (__sync_val_compare_and_swap(&rt_switch_data.released[slot], 0, 0)) return 0;
 }
 return -110;
}
SEC("syscall") int rt_switch_worker(const struct rt_switch_request *request)
{
 unsigned int slot = request->slot;
 if (slot >= RT_SWITCH_SLOTS || request->pad > 1) return -22;
 struct boundary_context ctx = {slot, 0, -11};
 if (request->operation == 10) {
  __sync_lock_test_and_set(&rt_switch_data.preentry_waiting, 1);
  for (unsigned int round = 0; round < 16; ++round) {
   fixture_loop(8388608, preentry_released, 0, 0);
   if (__sync_val_compare_and_swap(&rt_switch_data.preentry_released, 0, 0)) break;
  }
  if (!__sync_val_compare_and_swap(&rt_switch_data.preentry_released, 0, 0)) return -110;
 }
 fixture_loop(8388608, enter, &ctx, 0);
 if (ctx.result) return ctx.result;
 /* Resolve only at the stable entry. Each selected caller has two fixed
  * source call sites; no ordinary call queries this binding. */
 ebpfos_u64 selected = rt_switch_data.slots[slot].record.code_version;
 int result;
#ifdef RT_SWITCH_EFFECTS
 unsigned int method=request->pad;
 if (method>1) result=-22;
 else if (rt_switch_data.exports.cells[method].owner!=selected) result=-116;
 else if (selected==rt_switch_data.providers[0].version &&
          rt_switch_data.exports.cells[method].target==rt_switch_data.export_targets[0][method])
  result=method ? rt_segment_v1_max(request) : rt_segment_v1(request);
 else if (selected==rt_switch_data.providers[1].version &&
          rt_switch_data.exports.cells[method].target==rt_switch_data.export_targets[1][method])
  result=method ? rt_segment_v2_max(request) : rt_segment_v2(request);
 else result=-95;
#else
 if (selected == rt_switch_data.providers[0].version)
  result = request->pad ? rt_segment_v1_max(request) : rt_segment_v1(request);
 else if (selected == rt_switch_data.providers[1].version)
  result = request->pad ? rt_segment_v2_max(request) : rt_segment_v2(request);
 else result = -95;
#endif
 /* Both version-specific source and caller frames have returned before the
  * independent handover clears their record. */
 ctx.result = -11;
 fixture_loop(8388608, leave, &ctx, 0);
 return ctx.result ? ctx.result : result;
}
SEC("syscall") int rt_switch_control(const struct rt_switch_request *request)
{
 if (!request->operation) {
  if (request->slot >= RT_SWITCH_SLOTS) return -22;
  __sync_lock_test_and_set(&rt_switch_data.released[request->slot], 1); return 0;
 }
 if (request->operation == 2) {
  if (request->slot >= RT_SWITCH_SLOTS) return -22;
  return ebpfos_execution_change(&rt_switch_data.inventory, &rt_switch_data.slots[request->slot],
                                  request->incarnation, EBPFOS_EXECUTING, 0);
 }
 if (request->operation == 3) return ebpfos_execution_close(&rt_switch_data.inventory, &rt_switch_data.binding);
 if (request->operation == 4) return ebpfos_execution_reopen(&rt_switch_data.inventory, &rt_switch_data.binding, request->version);
 if (request->operation == 5) { __sync_lock_test_and_set(&rt_switch_data.preentry_released, 1); return 0; }
 if (request->operation == 6) {
  if (request->slot > 1) return -22;
  struct rt_switch_provider *provider = &rt_switch_data.providers[request->slot];
  ebpfos_link_begin(&rt_switch_data.selection, &rt_switch_data.required, 1);
  int error = ebpfos_link_consider(&rt_switch_data.selection, &provider->contract, provider->version);
  return error ? error : ebpfos_link_finish(&rt_switch_data.selection);
 }
 if (request->operation == 7) {
#ifdef RT_SWITCH_EFFECTS
  if (request->slot>1) return -22;
  return ebpfos_execution_publish_effects(&rt_switch_data.inventory,&rt_switch_data.binding,
   &rt_switch_data.scan,&rt_switch_data.selection,&rt_switch_data.ledgers[request->slot],&rt_switch_data.exports);
#else
  return ebpfos_execution_publish(&rt_switch_data.inventory, &rt_switch_data.binding,
                                   &rt_switch_data.scan, &rt_switch_data.selection);
#endif
 }
#ifdef RT_SWITCH_EFFECTS
 if (request->operation==8) {
  unsigned int version=request->slot, fault=request->pad;
  if (version>1 || fault>2) return -22;
  struct ebpfos_effect_ledger *ledger=&rt_switch_data.ledgers[version];
  int error=ebpfos_effect_begin(ledger,rt_switch_data.providers[version].version,2);
  if (!error) error=ebpfos_effect_record(ledger,&rt_switch_data.exports,0,rt_switch_data.export_targets[version][0]);
  if (!error) error=ebpfos_effect_record(ledger,&rt_switch_data.exports,1,rt_switch_data.export_targets[version][1]);
  /* Test-owned corrupt preparation. No failure-injection operation exists in
   * the product ledger or publisher. The stale inverse at 0/1 exercises a
   * refusal before any write / after one real binding write respectively. */
  if (!error && fault) ledger->records[fault-1].before.target^=1;
  return error;
 }
 if (request->operation==9) {
  if (request->slot>1) return -22;
  return ebpfos_execution_remove_effects(&rt_switch_data.inventory,&rt_switch_data.binding,
   &rt_switch_data.scan,&rt_switch_data.ledgers[request->slot],&rt_switch_data.exports);
 }
#endif
 long long snapshot = ebpfos_execution_snapshot(&rt_switch_data.inventory);
 if (snapshot < 0) return (int)snapshot;
 ebpfos_u64 generation = snapshot;
 ebpfos_drain_begin(&rt_switch_data.scan, rt_switch_data.binding.code_version, RT_SWITCH_SLOTS, generation);
 for (unsigned int i = 0; i < RT_SWITCH_SLOTS; ++i) {
  snapshot = ebpfos_execution_snapshot(&rt_switch_data.inventory);
  if (snapshot < 0) return (int)snapshot;
  int error = ebpfos_drain_consider(&rt_switch_data.scan, &rt_switch_data.slots[i].record, snapshot);
  if (error) return error;
 }
 snapshot = ebpfos_execution_snapshot(&rt_switch_data.inventory);
 if (snapshot < 0) return (int)snapshot;
 return ebpfos_drain_finish(&rt_switch_data.scan, snapshot);
}
SEC("syscall") int rt_switch_benchmark(const struct rt_switch_request *request)
{
 unsigned int version = request->pad, managed = request->operation;
 if (version > 1 || managed > 1) return -22;
 if (!managed) return version ? rt_bench_v2(request) : rt_bench_v1(request);
 struct boundary_context ctx = {2, 0, -11};
 fixture_loop(8388608, enter, &ctx, 0);
 if (ctx.result) return ctx.result;
 ebpfos_u64 selected = rt_switch_data.slots[2].record.code_version;
 int result;
 if (selected == rt_switch_data.providers[0].version) result = rt_bench_v1(request);
 else if (selected == rt_switch_data.providers[1].version) result = rt_bench_v2(request);
 else result = -95;
 ctx.result = -11;
 fixture_loop(8388608, leave, &ctx, 0);
 return ctx.result ? ctx.result : result;
}
char rt_switch_license[] SEC("license") = "GPL";
