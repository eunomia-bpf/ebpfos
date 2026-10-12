/* SPDX-License-Identifier: GPL-2.0-only */
#include "layout_fixture.h"
#ifndef RT_LAYOUT_TYPES_HEADER
#define RT_LAYOUT_TYPES_HEADER "layout_types.h"
#endif
#include RT_LAYOUT_TYPES_HEADER
#define SEC(s) __attribute__((section(s),used))
struct rt_layout_control_data rt_layout_control_data;
struct layout_boundary { unsigned int slot; ebpfos_u64 incarnation; int result;
#ifdef RT_LAYOUT_ARRIVALS
 ebpfos_u64 acceptance,claimant;
#endif
};
static long enter(unsigned int index,void *opaque)
{
 (void)index;struct layout_boundary *ctx=opaque;
 if(ctx->slot>=3){ctx->result=-22;return 1;}
 if(!ctx->incarnation){
  long long result;
#ifdef RT_LAYOUT_ARRIVALS
  if(ctx->acceptance){
   struct ebpfos_arrival_entry entry={ctx->acceptance,EBPFOS_TASK_SEGMENT};
   result=ebpfos_arrival_begin_bound(&rt_layout_control_data.inventory,&rt_layout_control_data.slots[ctx->slot],
    &rt_layout_control_data.binding,&rt_layout_control_data.arrivals[ctx->slot],&entry);
   if(result>0){ctx->claimant=result;result=rt_layout_control_data.slots[ctx->slot].incarnation;}
  }else
#endif
  result=ebpfos_execution_begin_bound(&rt_layout_control_data.inventory,&rt_layout_control_data.slots[ctx->slot],
   &rt_layout_control_data.binding,EBPFOS_TASK_SEGMENT);
  if(result==-11 && !__sync_val_compare_and_swap(&rt_layout_control_data.binding.closed,0,0))return 0;
  if(result<0){ctx->result=result;return 1;}
  ctx->incarnation=result;
 }
 ctx->result=ebpfos_execution_change(&rt_layout_control_data.inventory,&rt_layout_control_data.slots[ctx->slot],
  ctx->incarnation,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING);
 return ctx->result!=-11;
}
static long leave(unsigned int index,void *opaque)
{
 (void)index;struct layout_boundary *ctx=opaque;
 if(ctx->slot>=3){ctx->result=-22;return 1;}
 ctx->result=ebpfos_execution_change(&rt_layout_control_data.inventory,&rt_layout_control_data.slots[ctx->slot],
  ctx->incarnation,EBPFOS_EXECUTING,0);
 return ctx->result!=-11;
}
static long released(unsigned int index,void *opaque)
{
 (void)index;unsigned int slot=*(unsigned int *)opaque;
 if(slot>=3)return 1;
 return __sync_val_compare_and_swap(&rt_layout_control_data.released[slot],0,0)!=0;
}
#ifdef RT_LAYOUT_ARRIVALS
struct arrival_completion { unsigned int slot; ebpfos_u64 claimant; int result; };
static long complete_arrival(unsigned int unused,void *opaque)
{
 (void)unused;struct arrival_completion *command=opaque;
 if(command->slot>=3){command->result=-22;return 1;}
 command->result=ebpfos_arrival_complete(&rt_layout_control_data.inventory,
  &rt_layout_control_data.arrivals[command->slot],command->claimant);
 return command->result!=-11;
}
#endif
#ifdef RT_LAYOUT_NATIVE
static long fixture_loop(unsigned int count,long (*callback)(unsigned int,void *),void *context,unsigned long flags)
{ (void)flags;for(unsigned int i=0;i<count;++i)if(callback(i,context))return i+1;return count; }
#else
static long (*fixture_loop)(unsigned int,long (*)(unsigned int,void *),void *,unsigned long)=(void *)181;
#endif
int rt_layout_hold(unsigned int slot)
{
 if(slot>=3)return -22;
 unsigned int checkpoint=slot;
 for(unsigned int round=0;round<16;++round){fixture_loop(8388608,released,&checkpoint,0);
  if(__sync_val_compare_and_swap(&rt_layout_control_data.released[slot],0,0))return 0;}
 return -110;
}
SEC("syscall") int rt_layout_worker(const struct rt_layout_request *request)
{
 unsigned int slot=request->slot,method=request->method;
 if(slot>=3 || method>1)return -22;
 struct layout_boundary ctx={slot,0,-11};
#ifdef RT_LAYOUT_ARRIVALS
 ctx.acceptance=request->acceptance;
#endif
 fixture_loop(8388608,enter,&ctx,0);if(ctx.result)return ctx.result;
 int result=-95;
#ifdef RT_LAYOUT_ARRIVALS
 struct rt_layout_request retained;
 if(ctx.acceptance){
  /* The claim and execution holder prevent this owner from being recycled.
   * Keep the original validated slot; callback storage is not an index proof. */
  retained=*request;retained.seed=rt_layout_control_data.arrivals[slot].arguments.first;
  retained.method=rt_layout_control_data.arrivals[slot].arguments.second;
  request=&retained;method=retained.method;
  if(method>1){result=-22;goto completed;}
 }
#endif
 ebpfos_u64 selected=rt_layout_control_data.slots[slot].record.code_version;
 struct ebpfos_effect_cell *cell=&rt_layout_control_data.domain.exports.cells[method];
 if(cell->owner!=selected)result=-116;
 else if(selected==rt_layout_control_data.providers[0].version && cell->target==rt_layout_control_data.providers[0].targets[method])
  result=method?rt_layout_segment_v1_max(request):rt_layout_segment_v1_min(request);
 else if(selected==rt_layout_control_data.providers[1].version && cell->target==rt_layout_control_data.providers[1].targets[method])
  result=method?rt_layout_segment_v2_max(request):rt_layout_segment_v2_min(request);
#ifdef RT_LAYOUT_ARRIVALS
completed:
 if(ctx.acceptance){struct arrival_completion command={slot,ctx.claimant,-11};
  fixture_loop(8388608,complete_arrival,&command,0);if(command.result)result=command.result;}
#endif
 ctx.result=-11;fixture_loop(8388608,leave,&ctx,0);
 return ctx.result?ctx.result:result;
}
/* Migration callers are replaced by the separately compiled runtime drivers. */
#ifndef RT_LAYOUT_HANDOVER
static int archive_journal(int result)
{
 if(rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_ABORTED ||
    rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_PUBLISHED)
  for(unsigned int i=0;i<2;++i)
   if(rt_layout_control_data.domain.cursor.selected_version==rt_layout_control_data.providers[i].version)
    rt_layout_control_data.ledgers[i]=rt_layout_control_data.domain.journal;
 return result;
}
static int begin_migration(void)
{
 for(unsigned int i=0;i<2;++i)
  if(rt_layout_control_data.selection.selected==rt_layout_control_data.providers[i].version){
   rt_layout_control_data.preparation.selection=rt_layout_control_data.selection;
   rt_layout_control_data.preparation.journal=rt_layout_control_data.ledgers[i];
   rt_layout_control_data.preparation.objects=3;
   long long token=ebpfos_migration_begin(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
    &rt_layout_control_data.scan,&rt_layout_control_data.preparation,&rt_layout_control_data.domain);
   return token<0?(int)token:0;
  }
 return -116;
}
static int abort_migration(int error)
{
 return archive_journal(ebpfos_migration_abort(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
  &rt_layout_control_data.domain,rt_layout_control_data.domain.cursor.token,error));
}
static int publish_migration(unsigned int slot)
{
 /* The command names an expected candidate; a delayed predecessor command
  * cannot publish the newly prepared graph. The runtime owns its journal. */
 if(rt_layout_control_data.domain.cursor.selected_version!=rt_layout_control_data.providers[slot].version)
  return -116;
 return archive_journal(ebpfos_migration_publish(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
  &rt_layout_control_data.domain,rt_layout_control_data.domain.cursor.token));
}
static int copy_object(unsigned int slot,unsigned int seed)
{
  if(slot>=3 || seed>2)return -22;
  struct ebpfos_migration_cursor *cursor=&rt_layout_control_data.domain.cursor;
  if(cursor->phase!=EBPFOS_MIGRATION_COPYING || cursor->completed!=slot ||
     __sync_val_compare_and_swap(&rt_layout_control_data.inventory.generation,0,0)!=cursor->token)return -116;
  /* Fault 1 supplies a NULL inactive target; generated code refuses before
   * writes. The runtime then aborts from current active state. */
  int error;
  if(cursor->retiring_version==rt_layout_control_data.providers[0].version)
   error=rt_migrate_forward(&rt_layout_old.objects[slot],seed==1?0:&rt_layout_new.objects[slot]);
  else if(cursor->retiring_version==rt_layout_control_data.providers[1].version)
   error=rt_migrate_reverse(&rt_layout_new.objects[slot],seed==1?0:&rt_layout_old.objects[slot]);
  else error=-95;
  if(error)return abort_migration(error);
  return ebpfos_migration_advance(cursor,cursor->token,slot);
}
#endif
SEC("syscall") int rt_layout_manager(const struct rt_layout_request *request)
{
 unsigned int operation=request->operation,slot=request->slot,seed=request->seed;
#ifdef RT_LAYOUT_ARRIVALS
 if(operation==40){
  if(slot>=3 || request->method>1)return -22;
  struct ebpfos_arrival_arguments arguments={seed,request->method};
  long long result=ebpfos_arrival_accept(&rt_layout_control_data.inventory,&rt_layout_control_data.arrivals[slot],
   request->acceptance,&arguments);
  /* Store the full token in its owner record, never truncate it to BPF R0. */
  return result<0?(int)result:0;
 }
 if(operation==41){if(slot>=3)return -22;
  return ebpfos_arrival_complete(&rt_layout_control_data.inventory,&rt_layout_control_data.arrivals[slot],request->acceptance);}
#endif
 if(operation==0){if(slot>=3)return -22;__sync_lock_test_and_set(&rt_layout_control_data.released[slot],1);return 0;}
 if(operation==3)return ebpfos_execution_close(&rt_layout_control_data.inventory,&rt_layout_control_data.binding);
 if(operation==4){if(slot>1)return -22;return ebpfos_execution_reopen(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
  rt_layout_control_data.providers[slot].version);}
 if(operation==6){
  if(slot>1 || seed>2)return -22;
  struct rt_layout_provider *provider=&rt_layout_control_data.providers[slot];
  ebpfos_link_begin(&rt_layout_control_data.selection,&provider->contract,1);
  int error=ebpfos_link_consider(&rt_layout_control_data.selection,&provider->contract,provider->version);
  if(!error)error=ebpfos_link_finish(&rt_layout_control_data.selection);
  struct ebpfos_effect_ledger *ledger=&rt_layout_control_data.ledgers[slot];
  if(!error)error=ebpfos_effect_begin(ledger,provider->version,2);
  if(!error)error=ebpfos_effect_record(ledger,&rt_layout_control_data.domain.exports,0,provider->targets[0]);
  if(!error)error=ebpfos_effect_record(ledger,&rt_layout_control_data.domain.exports,1,provider->targets[1]);
  if(!error && seed){ /* Test-only stale predecessor, including absent cells. */
   struct ebpfos_effect_cell *before=&ledger->records[seed-1].before;
   before->target=before->target?(before->target^1):provider->targets[seed-1];
  }
  return error;
 }
 if(operation==7){if(slot>1)return -22;
  return ebpfos_execution_publish_effects(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,&rt_layout_control_data.scan,
   &rt_layout_control_data.selection,&rt_layout_control_data.ledgers[slot],&rt_layout_control_data.domain.exports);}
 if(operation==9){if(slot>1)return -22;
  return ebpfos_execution_remove_effects(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,&rt_layout_control_data.scan,
   &rt_layout_control_data.ledgers[slot],&rt_layout_control_data.domain.exports);}
 #ifndef RT_LAYOUT_HANDOVER
 if(operation==36){
  long long token=ebpfos_execution_begin(&rt_layout_control_data.inventory,&rt_layout_control_data.slots[2],
   rt_layout_control_data.providers[1].version,EBPFOS_TASK_SEGMENT);
  if(token<0)return token;rt_layout_control_data.stale_token=token;return 0;
 }
 if(operation==38)return ebpfos_execution_change(&rt_layout_control_data.inventory,&rt_layout_control_data.slots[2],
  rt_layout_control_data.stale_token,EBPFOS_PENDING_ENTRY,0);
 if(operation==34){if(slot>1)return -22;rt_layout_control_data.unrelated=rt_layout_control_data.ledgers[slot];return 0;}
 if(operation==35)return ebpfos_execution_remove_effects(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
  &rt_layout_control_data.scan,&rt_layout_control_data.unrelated,&rt_layout_control_data.domain.exports);
 if(operation==30){rt_layout_control_data.stale_token=rt_layout_control_data.domain.cursor.token;return 0;}
 if(operation==31)return archive_journal(ebpfos_migration_abort(&rt_layout_control_data.inventory,
  &rt_layout_control_data.binding,&rt_layout_control_data.domain,rt_layout_control_data.stale_token,-125));
 if(operation==32)return archive_journal(ebpfos_migration_publish(&rt_layout_control_data.inventory,
  &rt_layout_control_data.binding,&rt_layout_control_data.domain,rt_layout_control_data.stale_token));
 if(operation==33)return ebpfos_migration_advance(&rt_layout_control_data.domain.cursor,rt_layout_control_data.stale_token,slot);
 if(operation==20)return begin_migration();
 if(operation==21)return copy_object(slot,seed);
 if(operation==22){if(slot>1)return -22;
  return publish_migration(slot);}
 if(operation==26){
  if(slot>1)return -22;
  int error=begin_migration();if(error)return error;
  for(unsigned int i=0;i<3;++i){error=copy_object(i,0);if(error)return error;}
  error=publish_migration(slot);
  if(error && rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_COPYING)return abort_migration(error);
  return error;
 }
 /* Test-only interruption after an actual first export write. The normal
  * combined publication path already rolls this failure back immediately. */
 if(operation==27){if(slot>1)return -22;
  if(rt_layout_control_data.domain.cursor.phase!=EBPFOS_MIGRATION_COPYING ||
     __sync_val_compare_and_swap(&rt_layout_control_data.inventory.generation,0,0)!=rt_layout_control_data.domain.cursor.token)return -116;
  return ebpfos_effect_apply(&rt_layout_control_data.domain.journal,&rt_layout_control_data.domain.exports,
   rt_layout_control_data.domain.cursor.token);
 }
 if(operation==28){if(slot>1)return -22;
  if(rt_layout_control_data.domain.cursor.phase!=EBPFOS_MIGRATION_COPYING ||
     __sync_val_compare_and_swap(&rt_layout_control_data.inventory.generation,0,0)!=rt_layout_control_data.domain.cursor.token)return -116;
  rt_layout_control_data.domain.journal.records[0].after.target^=1; /* Fault injection and its exact repair. */
  return 0;
 }
 if(operation==23){if(slot>1)return -22;return abort_migration(-125);}
 if(operation==29){
  if(slot>1)return -22;
  /* A complete unrelated journal has no applied writes. Cancellation must
   * still reverse the actual transaction's first export write. */
  int error=ebpfos_effect_begin(&rt_layout_control_data.unrelated,rt_layout_control_data.providers[slot].version,1);
  if(error)return error;
  error=ebpfos_effect_record(&rt_layout_control_data.unrelated,&rt_layout_control_data.domain.exports,0,
   rt_layout_control_data.providers[slot].targets[0]);
  if(error)return error;
  rt_layout_control_data.preparation.journal=rt_layout_control_data.unrelated;
  return abort_migration(-125);
 }
 if(operation==24)return ebpfos_migration_advance(&rt_layout_control_data.domain.cursor,
  rt_layout_control_data.domain.cursor.token+2,slot);
 #endif
 if(operation==25){
  __sync_lock_test_and_set(&rt_layout_control_data.waiting,0);
  for(unsigned int i=0;i<3;++i)__sync_lock_test_and_set(&rt_layout_control_data.released[i],0);
  return 0;
 }
 long long snapshot=ebpfos_execution_snapshot(&rt_layout_control_data.inventory);if(snapshot<0)return snapshot;
#ifdef EBPFOS_ABSENT_DRAIN
 if(!rt_layout_control_data.binding.code_version)ebpfos_drain_begin_absent(&rt_layout_control_data.scan,3,snapshot);
 else
#endif
 ebpfos_drain_begin(&rt_layout_control_data.scan,rt_layout_control_data.binding.code_version,3,snapshot);
 for(unsigned int i=0;i<3;++i){snapshot=ebpfos_execution_snapshot(&rt_layout_control_data.inventory);if(snapshot<0)return snapshot;
  int error=ebpfos_drain_consider(&rt_layout_control_data.scan,&rt_layout_control_data.slots[i].record,snapshot);if(error)return error;}
 snapshot=ebpfos_execution_snapshot(&rt_layout_control_data.inventory);if(snapshot<0)return snapshot;
 return ebpfos_drain_finish(&rt_layout_control_data.scan,snapshot);
}
char rt_layout_license[] SEC("license")="GPL";
