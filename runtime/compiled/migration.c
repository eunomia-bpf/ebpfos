/* SPDX-License-Identifier: GPL-2.0-only */
#include "migration.h"
#include "execution_writer.h"
static int selection_ready(const struct ebpfos_link_scan *selection)
{
 if (selection->error) return selection->error;
 if (!selection->finished || selection->remaining || selection->matches!=1 || !selection->selected) return -EINVAL;
 return 0;
}
long long ebpfos_migration_begin(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_entry_binding *binding, const struct ebpfos_drain_scan *drain,
 const struct ebpfos_migration_preparation *preparation, struct ebpfos_migration_domain *domain)
{
 if (!inventory || !binding || !drain || !preparation || !domain) return -EINVAL;
 ebpfos_u64 generation;
 int error=claim(inventory,&generation);
 if (error) return error;
 error=drained(binding,drain,generation);
 if (!error) error=selection_ready(&preparation->selection);
 if (!error && preparation->selection.selected==binding->code_version) error=-EALREADY;
 if (!error && preparation->journal.owner!=preparation->selection.selected) error=-ESTALE;
 if (!error && (!preparation->objects || preparation->journal.state!=EBPFOS_EFFECT_PREPARED ||
     preparation->journal.applied || !preparation->journal.expected ||
     preparation->journal.expected!=preparation->journal.recorded ||
     preparation->journal.recorded>EBPFOS_EFFECT_CAPACITY)) error=-EINVAL;
 if (error) {release(inventory,generation);return error;}
 domain->journal=preparation->journal;
 domain->cursor.token=generation+1;
 domain->cursor.retiring_version=binding->code_version;
 domain->cursor.selected_version=preparation->selection.selected;
 domain->cursor.expected=preparation->objects;domain->cursor.completed=0;
 domain->cursor.error=0;__sync_lock_test_and_set(&domain->cursor.phase,EBPFOS_MIGRATION_COPYING);
 return generation+1;
}
int ebpfos_migration_advance(struct ebpfos_migration_cursor *cursor, ebpfos_u64 token, ebpfos_u64 index)
{
 if (!cursor) return -EINVAL;
 if (!token || cursor->token!=token || __sync_val_compare_and_swap(&cursor->phase,0,0)!=EBPFOS_MIGRATION_COPYING) return -ESTALE;
 if (index!=cursor->completed || cursor->completed>=cursor->expected) return -EINVAL;
 ++cursor->completed;return 0;
}
static int owned(struct ebpfos_execution_inventory *inventory, struct ebpfos_entry_binding *binding,
                  struct ebpfos_migration_cursor *cursor, ebpfos_u64 token)
{
 if (token!=cursor->token || !cursor->token || !(cursor->token&1) || cursor->token>(~0ULL>>1) ||
     __sync_val_compare_and_swap(&inventory->generation,0,0)!=cursor->token ||
     cursor->retiring_version!=binding->code_version) return -ESTALE;
 if (!__sync_val_compare_and_swap(&binding->closed,0,0)) return -EBUSY;
 return 0;
}
static void release_command(struct ebpfos_migration_cursor *cursor,unsigned int phase)
{ __sync_val_compare_and_swap(&cursor->phase,phase,EBPFOS_MIGRATION_COPYING); }
static int command(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_cursor *cursor,ebpfos_u64 token,unsigned int phase)
{
 if(!token || !(token&1) || token>(~0ULL>>1))return -ESTALE;
 unsigned int seen=__sync_val_compare_and_swap(&cursor->phase,EBPFOS_MIGRATION_COPYING,phase);
 if(seen!=EBPFOS_MIGRATION_COPYING)
  return seen==EBPFOS_MIGRATION_ABORTING || seen==EBPFOS_MIGRATION_PUBLISHING || seen==EBPFOS_MIGRATION_COPY_OWNED?-EBUSY:-ESTALE;
 /* A completed command may have released the writer and a new transaction
  * may have begun before this CAS. Recheck after taking command ownership. */
 int error=owned(inventory,binding,cursor,token);
 if(error)release_command(cursor,phase);
 return error;
}
int ebpfos_migration_copy_claim(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token,ebpfos_u64 index)
{
 if(!inventory || !binding || !domain)return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 int error=command(inventory,binding,cursor,token,EBPFOS_MIGRATION_COPY_OWNED);
 if(error)return error;
 if(index!=cursor->completed || cursor->completed>=cursor->expected){
  release_command(cursor,EBPFOS_MIGRATION_COPY_OWNED);return -EINVAL;
 }
 return 0;
}
int ebpfos_migration_copy_finish(struct ebpfos_migration_cursor *cursor,ebpfos_u64 token,ebpfos_u64 index,int error)
{
 if(!cursor)return -EINVAL;
 if(!token || token!=cursor->token || __sync_val_compare_and_swap(&cursor->phase,0,0)!=EBPFOS_MIGRATION_COPY_OWNED)return -ESTALE;
 if(index!=cursor->completed || cursor->completed>=cursor->expected)return -EINVAL;
 if(!error)++cursor->completed;
 release_command(cursor,EBPFOS_MIGRATION_COPY_OWNED);return error;
}
static long long prepare_abort(struct ebpfos_migration_domain *domain,ebpfos_u64 token,int error,unsigned int phase)
{
 struct ebpfos_effect_ledger *ledger=&domain->journal;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 if(ledger->state!=EBPFOS_EFFECT_ROLLED_BACK || ledger->applied){
  int status=ebpfos_effect_rollback(ledger,&domain->exports);
  if(status){release_command(cursor,phase);return status;}
 }
 cursor->error=error;
 __sync_lock_test_and_set(&cursor->phase,EBPFOS_MIGRATION_ABORTING);
 return token;
}
long long ebpfos_migration_abort_prepare(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token,int error)
{
 if(!inventory || !binding || !domain)return -EINVAL;
 int status=command(inventory,binding,&domain->cursor,token,EBPFOS_MIGRATION_ABORTING);
 if(status)return status;
#ifdef EBPFOS_TEST_MIGRATION_ABORT_HOLD
 ebpfos_test_migration_abort_hold(token);
#endif
 return prepare_abort(domain,token,error,EBPFOS_MIGRATION_ABORTING);
}
long long ebpfos_migration_publish_claim(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token)
{
 if(!inventory || !binding || !domain)return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 int error=command(inventory,binding,cursor,token,EBPFOS_MIGRATION_PUBLISHING);
 if(error)return error;
 if(!cursor->expected || cursor->completed!=cursor->expected){
  release_command(cursor,EBPFOS_MIGRATION_PUBLISHING);return -EAGAIN;
 }
 return token;
}
long long ebpfos_migration_publish_ready(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token)
{
 if(!inventory || !binding || !domain)return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 if(__sync_val_compare_and_swap(&cursor->phase,0,0)!=EBPFOS_MIGRATION_PUBLISHING)return -ESTALE;
 int error=owned(inventory,binding,cursor,token);if(error)return error;
 struct ebpfos_effect_ledger *ledger=&domain->journal;
 error=ebpfos_effect_apply(ledger,&domain->exports,token);
 if(!error)error=ebpfos_effect_commit(ledger);
 if(error)return prepare_abort(domain,token,error,EBPFOS_MIGRATION_PUBLISHING);
 cursor->error=0;return token;
}
long long ebpfos_migration_publish_failed(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token,int error)
{
 if(!inventory || !binding || !domain)return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 if(__sync_val_compare_and_swap(&cursor->phase,0,0)!=EBPFOS_MIGRATION_PUBLISHING)return -ESTALE;
 int status=owned(inventory,binding,cursor,token);if(status)return status;
 return prepare_abort(domain,token,error,EBPFOS_MIGRATION_PUBLISHING);
}
long long ebpfos_migration_publish_prepare(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token)
{
 long long claimed=ebpfos_migration_publish_claim(inventory,binding,domain,token);
 if(claimed<0)return claimed;
 return ebpfos_migration_publish_ready(inventory,binding,domain,token);
}
int ebpfos_migration_prepared(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token)
{
 if(!inventory || !binding || !domain)return -EINVAL;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 unsigned phase=__sync_val_compare_and_swap(&cursor->phase,0,0);
 if(phase!=EBPFOS_MIGRATION_ABORTING && phase!=EBPFOS_MIGRATION_PUBLISHING)return -ESTALE;
 int error=owned(inventory,binding,cursor,token);if(error)return error;
 return phase;
}
int ebpfos_migration_complete(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token)
{
 int phase=ebpfos_migration_prepared(inventory,binding,domain,token);
 if(phase<0)return phase;
 struct ebpfos_migration_cursor *cursor=&domain->cursor;
 int error;
 struct ebpfos_effect_ledger *ledger=&domain->journal;
 if(phase==EBPFOS_MIGRATION_ABORTING){
  if(ledger->state!=EBPFOS_EFFECT_ROLLED_BACK || ledger->applied)return -EAGAIN;
  __sync_lock_test_and_set(&cursor->phase,EBPFOS_MIGRATION_ABORTED);
 }else{
  if(ledger->state!=EBPFOS_EFFECT_PUBLISHED || ledger->applied!=ledger->recorded)return -EAGAIN;
  binding->code_version=cursor->selected_version;binding->incarnation=token;
  __sync_lock_test_and_set(&cursor->phase,EBPFOS_MIGRATION_PUBLISHED);
  __sync_val_compare_and_swap(&binding->closed,1,0);
 }
 error=cursor->error;release(inventory,token-1);return error;
}
int ebpfos_migration_abort(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token,int error)
{
 long long ready=ebpfos_migration_abort_prepare(inventory,binding,domain,token,error);
 if(ready<0)return ready;
 return ebpfos_migration_complete(inventory,binding,domain,ready);
}
int ebpfos_migration_publish(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 struct ebpfos_migration_domain *domain,ebpfos_u64 token)
{
 long long ready=ebpfos_migration_publish_prepare(inventory,binding,domain,token);
 if(ready<0)return ready;
 return ebpfos_migration_complete(inventory,binding,domain,ready);
}
