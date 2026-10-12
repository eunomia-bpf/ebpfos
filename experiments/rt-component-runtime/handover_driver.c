/* SPDX-License-Identifier: GPL-2.0-only */
/* This caller is replaced with the migration component it directly calls. */
#include "handover_fixture.h"
#include "layout_fixture.h"
#include "layout_types.h"
static int archive_journal(int error)
{
 for(unsigned int i=0;i<2;++i)
  if(rt_layout_control_data.domain.cursor.selected_version==rt_layout_control_data.providers[i].version &&
    (rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_ABORTED ||
     rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_PUBLISHED))
   rt_layout_control_data.ledgers[i]=rt_layout_control_data.domain.journal;
 return error;
}
static int cancel(int error,ebpfos_u64 token)
{
 return archive_journal(ebpfos_migration_abort(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
  &rt_layout_control_data.domain,token,error));
}
static int copy(unsigned int index,ebpfos_u64 token)
{
 if(rt_layout_control_data.domain.cursor.token!=token ||
    rt_layout_control_data.domain.cursor.phase!=EBPFOS_MIGRATION_COPYING ||
    rt_layout_control_data.inventory.generation!=token)return -116;
 int error;
 if(rt_layout_control_data.domain.cursor.retiring_version==rt_layout_control_data.providers[0].version)
  error=rt_migrate_forward(&rt_layout_old.objects[index],&rt_layout_new.objects[index]);
 else if(rt_layout_control_data.domain.cursor.retiring_version==rt_layout_control_data.providers[1].version)
  error=rt_migrate_reverse(&rt_layout_new.objects[index],&rt_layout_old.objects[index]);
 else return -95;
 if(error)return cancel(error,token);
 return ebpfos_migration_advance(&rt_layout_control_data.domain.cursor,token,index);
}
/* Low word is the source errno; high word retains this entry's continuation.
 * The independent handover consumes this scalar and knows no domain layout. */
static long long disposition(int error,unsigned int pending)
{ return (ebpfos_u64)(unsigned int)error | ((ebpfos_u64)pending<<32); }
static long long current_disposition(int error)
{ return disposition(error,rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_COPYING); }
long long rt_runtime_driver(unsigned int operation)
{
 if(operation>3)return disposition(-22,0);
 ++rt_handover_data.drivers;
 /* Independent entry/continuation ownership prevents reuse during this frame.
  * Keep that transaction token across holds and all following engine calls. */
 ebpfos_u64 token=rt_layout_control_data.domain.cursor.token;
 if(operation<2){
  rt_layout_control_data.preparation.selection=rt_layout_control_data.selection;
  for(unsigned int i=0;i<2;++i)
   if(rt_layout_control_data.selection.selected==rt_layout_control_data.providers[i].version)
    rt_layout_control_data.preparation.journal=rt_layout_control_data.ledgers[i];
  rt_layout_control_data.preparation.objects=3;
  long long begun=ebpfos_migration_begin(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,
   &rt_layout_control_data.scan,&rt_layout_control_data.preparation,&rt_layout_control_data.domain);
  if(begun<0)return disposition(begun,0);token=begun;
  rt_handover_data.first=RT_RUNTIME_VERSION;
  int error=copy(0,token);if(error)return current_disposition(error);
  if(operation==1)return disposition(0,1); /* Actual partial migration continues in another entry. */
  error=rt_runtime_hold();if(error)return current_disposition(cancel(error,token));
 }
 rt_handover_data.second=RT_RUNTIME_VERSION;
 if(operation==3)return current_disposition(cancel(-125,token));
 for(unsigned int i=1;i<3;++i){int error=copy(i,token);if(error)return current_disposition(error);}
 int error=ebpfos_migration_publish(&rt_layout_control_data.inventory,&rt_layout_control_data.binding,&rt_layout_control_data.domain,token);
 if(error && rt_layout_control_data.domain.cursor.phase==EBPFOS_MIGRATION_COPYING)error=cancel(error,token);
 if(!error)++rt_handover_data.finished;
 return current_disposition(archive_journal(error));
}
