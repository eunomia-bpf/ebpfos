/* Diagnostic historical journal retention after command release. */
/* SPDX-License-Identifier: GPL-2.0-only */
#include "../../runtime/link/compiled/entry_set_migration.h"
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
 if(migration->transaction.cursor.phase==EBPFOS_MIGRATION_PUBLISHED){
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
  ebpfos_test_migration_retention_hold(migration->transaction.cursor.token);
#endif
  registration->ledger=migration->transaction.journal;registration->set.state=EBPFOS_SET_PUBLISHED;
 }else if(migration->transaction.cursor.phase==EBPFOS_MIGRATION_ABORTED){
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
  ebpfos_test_migration_retention_hold(migration->transaction.cursor.token);
#endif
  registration->ledger=migration->transaction.journal;registration->set.state=EBPFOS_SET_READY;
 }
}
int ebpfos_entry_set_migration_publish(struct ebpfos_program_effect_domain *execution,struct ebpfos_entry_set_migration *migration,
 struct ebpfos_entry_set_registration *registration,ebpfos_u64 token)
{
 if(!execution || !migration || !registration)return -EINVAL;
 int error=candidate(migration,registration,token);if(error)return error;
 error=ebpfos_migration_publish(&execution->inventory,&execution->binding,&migration->transaction,token);
 retain_result(migration,registration);return error;
}
int ebpfos_entry_set_migration_abort(struct ebpfos_program_effect_domain *execution,struct ebpfos_entry_set_migration *migration,
 struct ebpfos_entry_set_registration *registration,ebpfos_u64 token,int error)
{
 if(!execution || !migration || !registration)return -EINVAL;
 int status=candidate(migration,registration,token);if(status)return status;
 status=ebpfos_migration_abort(&execution->inventory,&execution->binding,&migration->transaction,token,error);
 retain_result(migration,registration);return status;
}
