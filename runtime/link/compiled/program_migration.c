/* SPDX-License-Identifier: GPL-2.0-only */
#include "program_migration.h"
#include <linux/errno.h>
long long ebpfos_program_migration_begin(struct ebpfos_program_effect_domain *execution,const struct ebpfos_drain_scan *drain,
 struct ebpfos_program_migration *migration,struct ebpfos_program_registration *registration)
{
 if(!execution || !drain || !migration || !registration)return -EINVAL;
 if(registration->reference.state!=EBPFOS_PROGRAM_PREPARED || !registration->reference.handle)return -EINVAL;
 if(migration->preparation.selection.selected!=registration->reference.handle ||
    registration->ledger.owner!=registration->reference.handle)return -ESTALE;
 migration->preparation.journal=registration->ledger;
 long long token=ebpfos_migration_begin(&execution->inventory,&execution->binding,drain,&migration->preparation,&migration->transaction);
 if(token>0)registration->reference.state=EBPFOS_PROGRAM_MIGRATING;
 return token;
}
static int candidate(struct ebpfos_program_migration *migration,struct ebpfos_program_registration *registration,ebpfos_u64 token)
{
 if(!token || migration->transaction.cursor.token!=token || registration->reference.state!=EBPFOS_PROGRAM_MIGRATING ||
    registration->reference.handle!=migration->transaction.cursor.selected_version)return -ESTALE;
 return 0;
}
static void retain_result(struct ebpfos_program_migration *migration,struct ebpfos_program_registration *registration)
{
 /* A successful prepare retains the command and writer through these stores. */
 unsigned phase=__sync_val_compare_and_swap(&migration->transaction.cursor.phase,0,0);
#ifdef EBPFOS_TEST_MIGRATION_RETENTION_HOLD
 ebpfos_test_migration_retention_hold(migration->transaction.cursor.token);
#endif
 registration->ledger=migration->transaction.journal;
 registration->reference.state=phase==EBPFOS_MIGRATION_PUBLISHING?EBPFOS_PROGRAM_PUBLISHED:EBPFOS_PROGRAM_PREPARED;
}
int ebpfos_program_migration_publish(struct ebpfos_program_effect_domain *execution,struct ebpfos_program_migration *migration,
 struct ebpfos_program_registration *registration,ebpfos_u64 token)
{
 if(!execution || !migration || !registration)return -EINVAL;
 int error=candidate(migration,registration,token);
 if(error)return error;
 long long ready=ebpfos_migration_publish_prepare(&execution->inventory,&execution->binding,&migration->transaction,token);
 if(ready<0)return ready;
 retain_result(migration,registration);
 return ebpfos_migration_complete(&execution->inventory,&execution->binding,&migration->transaction,ready);
}
int ebpfos_program_migration_abort(struct ebpfos_program_effect_domain *execution,struct ebpfos_program_migration *migration,
 struct ebpfos_program_registration *registration,ebpfos_u64 token,int error)
{
 if(!execution || !migration || !registration)return -EINVAL;
 int status=candidate(migration,registration,token);
 if(status)return status;
 long long ready=ebpfos_migration_abort_prepare(&execution->inventory,&execution->binding,&migration->transaction,token,error);
 if(ready<0)return ready;
 retain_result(migration,registration);
 return ebpfos_migration_complete(&execution->inventory,&execution->binding,&migration->transaction,ready);
}
