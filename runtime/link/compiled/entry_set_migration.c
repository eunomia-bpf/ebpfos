/* SPDX-License-Identifier: GPL-2.0-only */
#include "entry_set_migration.h"
#include <linux/errno.h>
long long ebpfos_entry_set_migration_begin(struct ebpfos_program_effect_domain *execution,const struct ebpfos_drain_scan *drain,
 struct ebpfos_entry_set_migration *migration,struct ebpfos_entry_set_registration *registration)
{
 if(!execution || !drain || !migration || !registration)return -EINVAL;
 struct ebpfos_entry_set *set=&registration->set;
 if(set->state!=EBPFOS_SET_READY || !set->handle || set->loaded!=set->expected)return -EAGAIN;
 if(migration->preparation.selection.selected!=set->handle || registration->ledger.owner!=set->handle)return -ESTALE;
 migration->preparation.journal=registration->ledger;
 long long token=ebpfos_migration_begin(&execution->inventory,&execution->binding,drain,&migration->preparation,&migration->transaction);
 if(token>0)set->state=EBPFOS_SET_MIGRATING;
 return token;
}
static int candidate(struct ebpfos_entry_set_migration *migration,struct ebpfos_entry_set_registration *registration,ebpfos_u64 token)
{
 if(!token || migration->transaction.cursor.token!=token || registration->set.state!=EBPFOS_SET_MIGRATING ||
    registration->set.handle!=migration->transaction.cursor.selected_version)return -ESTALE;
 return 0;
}
static void retain_result(struct ebpfos_entry_set_migration *migration,struct ebpfos_entry_set_registration *registration)
{
 /* Only a successful prepare's owner reaches here, with command and writer
  * still reserved. The retained journal cannot be reused under these stores. */
 unsigned phase=__sync_val_compare_and_swap(&migration->transaction.cursor.phase,0,0);
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
 ebpfos_test_migration_retention_hold(migration->transaction.cursor.token);
#endif
 registration->ledger=migration->transaction.journal;
 registration->set.state=phase==EBPFOS_MIGRATION_PUBLISHING?EBPFOS_SET_PUBLISHED:EBPFOS_SET_READY;
}
int ebpfos_entry_set_migration_publish(struct ebpfos_program_effect_domain *execution,struct ebpfos_entry_set_migration *migration,
 struct ebpfos_entry_set_registration *registration,ebpfos_u64 token)
{
 if(!execution || !migration || !registration)return -EINVAL;
 int error=candidate(migration,registration,token);if(error)return error;
 long long ready=ebpfos_migration_publish_prepare(&execution->inventory,&execution->binding,&migration->transaction,token);
 if(ready<0)return ready;
 retain_result(migration,registration);
 return ebpfos_migration_complete(&execution->inventory,&execution->binding,&migration->transaction,ready);
}
int ebpfos_entry_set_migration_abort(struct ebpfos_program_effect_domain *execution,struct ebpfos_entry_set_migration *migration,
 struct ebpfos_entry_set_registration *registration,ebpfos_u64 token,int error)
{
 if(!execution || !migration || !registration)return -EINVAL;
 int status=candidate(migration,registration,token);if(status)return status;
 long long ready=ebpfos_migration_abort_prepare(&execution->inventory,&execution->binding,&migration->transaction,token,error);
 if(ready<0)return ready;
 retain_result(migration,registration);
 return ebpfos_migration_complete(&execution->inventory,&execution->binding,&migration->transaction,ready);
}
